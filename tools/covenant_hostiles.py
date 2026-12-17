"""Bake the Covenant's living human and elven foes into ordinary enemy slots.

Keep the existing server identities, combat cues, ally/foe distinction and
bounded client cache. Each model is one skinned draw with a real Sidekick
skeleton. Only the offline subprocess imports the FBX reader.
"""
from copy import deepcopy
from functools import cache
from io import BytesIO
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np

from covenant_library import DOWNLOADS, LOCAL, ROOT, read
from covenant_wardrobe import ART, WIRE, human_enemy_appearance
from prepare_sidekick_combat import fbx_from_zip
from prepare_sidekick_lab import paint_palette
from verify_sidekick_lab import accessor


PYTHON = ROOT / 'build/blender-tools/bin/python'
PREVIEW = LOCAL / 'covenant-crowns/hostiles'
DEFAULTS = ROOT / 'apps/client/src/sidekick_customiser/player-defaults.json'
# Wardrobe variant, idle, attack, hit direction, fall direction, blade scale.
CAST = {
    'pirate': (0, 'Base', 'LightCombo01A', 'F', 'F', .85),
    'pirate_captain': (2, 'EnergeticStance01', 'LightFencing01', 'R', 'B', 1.),
    'witch': (3, 'Menacing01_Loop', 'HeavyStab01', 'L', 'L', .61),
    'dark_elf': (1, 'Base', 'LightFencing01', 'F', 'F', .93),
}

# The player palette from apps/client/src/sidekick_customiser.rs. Only the
# swatch families assigned in covenant_wardrobe._swatches are overridden.
SWATCHES = {
    'human': 'F2D3BA DCAC8A BB8763 8F644A 79513B 61402F 493124 34231D',
    'aelari': 'F8E1CF F2CDB3 E9BD9D E0B18B C4956E A67B57 8C654B 704F3D',
    'hair': '252226 3C2C27 584034 7E5037 985B3E C2A171 8C8580 D1C8BA',
    'iris': '39281F 654733 81653D 887144 5B6E4B 536F7D 727C82 88837B',
    'cloth': 'C3B599 927650 664B36 733F42 556648 435A71 63546D 373639',
    'metal': 'B5B3AC 92989C 6E777C 4F585E 393D41 AC935F 8D6C48 936849',
}


def outfit(catalogue, selected):
    """Resolve the same fixed facial parts, slot overrides and dyes as player decoding."""
    race = WIRE['races'][selected['race']]
    table = WIRE['parts'][race['parts']]
    preset = next(p for p in catalogue['presets'] if p['id'] == race['preset'])
    approved = read(DEFAULTS)[race['preset']]
    layers = {int(k): v for k, v in (preset['parts'] | approved['parts']).items()
              if v and (int(k) <= 9 or 35 <= int(k) <= 37)}
    for slot, choice in zip(sorted(map(int, table)), selected['parts'], strict=True):
        if choice:
            layers[slot] = table[str(slot)][choice-1]
    parts = catalogue['parts']
    # A captain's tricorne replaces the hair slot, as in the customiser.
    if parts[layers[10]]['name'].startswith('SK_PIRT_CAPT_04_'):
        layers.pop(2, None)
        layers[22] = next(k for k, p in parts.items()
                          if p['name'] == 'SK_PIRT_CAPT_04_22AHED_HU01'
                          and preset['pack'] in p['packs'])
    if selected['female']:
        base = 'SK_ELVN_BASE_01_' if race['id'] == 'aelari' else 'SK_HUMN_BASE_01_'
        layers[38] = next(k for k, p in parts.items()
                          if p['slot'] == 38 and p['name'].startswith(base)
                          and preset['pack'] in p['packs'])
    if not set(range(10, 22)) <= layers.keys():
        raise ValueError('Hostile wardrobe requires a complete outfit')
    colours = preset['colours'] | approved['colours']
    for i, prop in enumerate(WIRE['palette']):
        swatch = (selected['colours'][i // 2] >> (4 * (i % 2))) & 15
        if swatch:
            family = (race['id'] if prop <= 14 else 'iris' if 22 <= prop <= 27 else
                      'hair' if 30 <= prop <= 37 else 'metal' if 160 <= prop <= 165 else 'cloth')
            colours[str(prop)] = list(bytes.fromhex(SWATCHES[family].split()[swatch-1]))
    pixels = paint_palette(catalogue['base_palette'], catalogue['properties'], colours)
    buff, heavy = (.36, .03) if race['id'] == 'human' else (0., 0.)
    morphs = dict(masculineFeminine=float(selected['female']), defaultBuff=buff, defaultHeavy=heavy)
    return [parts[k] for _, k in sorted(layers.items())], pixels, morphs


def takes(species, female):
    _, stance, attack, hit, death, _ = CAST[species]
    gait = 'Femn' if female else 'Masc'
    return dict(Idle=f'A_MOD_SWD_Idle_{stance}_Neut',
                Walk=f'A_MOD_BL_Walk_FwdStrafeF_{gait}', Run=f'A_MOD_BL_Run_FwdStrafeF_{gait}',
                Attack=f'A_MOD_SWD_Attack_{attack}_Neut', Hit=f'A_MOD_SWD_Hit_{hit}_React_Neut',
                Death=f'A_MOD_SWD_Death_{death}_Neut')


def _part(part, joint_ids, morphs):
    from convert_polygon_sidekick import dense_vec3
    from fit_polygon_headwear import read as glb

    doc, data = glb(ART / part['glb'])
    skin, = doc['skins']
    mesh, = doc['meshes']
    names = mesh.get('extras', {}).get('targetNames', [])
    # Parts from different packs can have differently ordered joint palettes.
    parents = {j: i for i, node in enumerate(doc['nodes']) for j in node.get('children', [])}
    remap = []
    for j in skin['joints']:
        # Unanimated cloth and hair sockets follow their nearest driven ancestor.
        while doc['nodes'][j]['name'] not in joint_ids:
            j = parents[j]
        remap.append(joint_ids[doc['nodes'][j]['name']])
    indices = np.asarray(remap)
    for primitive in mesh['primitives']:
        attrs = {k: accessor(doc, data, v) for k, v in primitive['attributes'].items()}
        for key in ('POSITION', 'NORMAL'):
            base = attrs[key].astype(float)
            for name, target in zip(names, primitive.get('targets', []), strict=True):
                weight = morphs.get(name.rsplit('.', 1)[-1], 0.)
                if weight and key in target:
                    base += weight * dense_vec3(doc, data, target[key])
            attrs[key] = base
        yield (attrs['POSITION'], attrs['NORMAL'], attrs['TEXCOORD_0'],
               indices[attrs['JOINTS_0']], attrs['WEIGHTS_0'],
               accessor(doc, data, primitive['indices']))


def _weapon(driver, binary, rest, length):
    """Bind the driver's actual sword to its socket with the wardrobe's metal dye."""
    sword, = [i for i, n in enumerate(driver['nodes']) if n['name'] == 'SidekickDemoSword']
    grip, = [i for i, n in enumerate(driver['nodes']) if sword in n.get('children', [])]
    if driver['nodes'][grip]['name'] != 'prop_r':
        raise ValueError('Unexpected Sidekick weapon socket')
    primitive, = driver['meshes'][driver['nodes'][sword]['mesh']]['primitives']
    attrs = primitive['attributes']
    binding = rest[sword]
    positions = accessor(driver, binary, attrs['POSITION']) * length
    positions = positions @ binding[:3, :3].T + binding[:3, 3]
    normals = accessor(driver, binary, attrs['NORMAL']) @ np.linalg.inv(binding[:3, :3])
    count = len(positions)
    return (positions, normals, np.tile([8.5/16., 1.-10.5/16.], (count, 1)),
            np.full((count, 4), grip), np.tile([1., 0., 0., 0.], (count, 1)),
            accessor(driver, binary, primitive['indices']))


def _compact(buffer, pieces, rig, rest):
    """Drop IK targets, unused fingers and empty equipment sockets with their curves."""
    doc = buffer.doc
    nodes = doc['nodes']
    joints = doc['skins'][0]['joints']
    parents = {j: i for i, node in enumerate(nodes) for j in node.get('children', [])}
    used = {i for i, node in enumerate(nodes) if node['name'] in ('Eyes', 'SidekickOutfit')}
    for _, _, _, ids, weights, _ in pieces:
        used.update(map(int, np.unique(ids[weights > 0.])))
    for j in tuple(used):
        while j in parents:
            j = parents[j]
            used.add(j)
    remap = {j: i for i, j in enumerate(sorted(used))}
    doc['nodes'] = [nodes[j] for j in sorted(used)]
    doc['scenes'][0]['nodes'] = [remap[doc['scenes'][0]['nodes'][0]]]
    for node in doc['nodes']:
        children = [remap[j] for j in node.pop('children', []) if j in used]
        if children:
            node['children'] = children
    kept = [j for j in joints if j in used]
    inverse = np.linalg.inv(np.stack([rest[i] for i in kept])).transpose((0, 2, 1))
    doc['skins'] = [dict(joints=[remap[j] for j in kept],
                         inverseBindMatrices=buffer.array(inverse, 'MAT4', target=None))]
    lookup = np.zeros(len(joints), dtype=int)
    lookup[kept] = np.arange(len(kept))
    for _, _, _, ids, _, _ in pieces:
        ids[:] = lookup[ids]
    channels = [i for i, j in enumerate(rig.nodes) if j in used]
    return channels, [remap[rig.nodes[i]] for i in channels]


def _mesh(buffer, pieces, palette):
    from PIL import Image

    positions, normals, uv, joints, weights, indices = zip(*pieces, strict=True)
    offsets = np.cumsum([0, *map(len, positions[:-1])])
    triangles = np.concatenate([faces.astype(int) + offset
                                for faces, offset in zip(indices, offsets, strict=True)])
    normals = np.vstack(normals)
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    attrs = dict(POSITION=buffer.array(np.vstack(positions), 'VEC3', bounds=True),
                 NORMAL=buffer.array(normals, 'VEC3'), TEXCOORD_0=buffer.array(np.vstack(uv), 'VEC2'),
                 JOINTS_0=buffer.array(np.vstack(joints), 'VEC4', '<u2'),
                 WEIGHTS_0=buffer.array(np.vstack(weights), 'VEC4'))
    faces = buffer.array(triangles, 'SCALAR', '<u4', target=34963)
    png = BytesIO()
    Image.frombytes('RGBA', (32, 32), palette).save(png, format='PNG')
    buffer.doc.update(
        meshes=[dict(primitives=[dict(attributes=attrs, indices=faces, material=0)])],
        materials=[dict(name='Sidekick', doubleSided=True, pbrMetallicRoughness=dict(
            baseColorTexture=dict(index=0), metallicFactor=0., roughnessFactor=.78))],
        textures=[dict(source=0, sampler=0)], samplers=[dict(magFilter=9728, minFilter=9728)],
        images=[dict(bufferView=buffer.view(png.getvalue()), mimeType='image/png')])


def _rig():
    from convert_polygon_sidekick import Buffer
    from rebake_sidekick_dwarf_animations import DwarfRig
    from verify_synty_character import read as glb, world

    driver, binary = glb(ART / 'races/human/player-motion.glb')
    rest = world(driver)
    armature, = driver['scenes'][0]['nodes']
    nodes = deepcopy(driver['nodes'])
    sword = nodes.pop()
    if sword['name'] != 'SidekickDemoSword' or armature != len(nodes)-1:
        raise ValueError('Unexpected Sidekick driver layout')
    for node in nodes:
        if len(nodes) in node.get('children', []):
            node.pop('children')
    joint_ids = {n['name']: i for i, n in enumerate(nodes[:armature])}
    joints = list(range(armature))
    eye = np.mean([nodes[joint_ids[k]]['translation'] for k in ('eye_l', 'eye_r')], axis=0)
    nodes[joint_ids['head']]['children'].append(len(nodes))
    nodes.append(dict(name='Eyes', translation=eye.tolist()))
    nodes.append(dict(name='SidekickOutfit', mesh=0, skin=0))
    nodes.append(dict(name='Sidekick', children=[armature, len(nodes)-1]))
    seed = dict(asset=dict(version='2.0', generator='Theia Sidekick foe'),
                scene=0, scenes=[dict(nodes=[len(nodes)-1])], nodes=nodes,
                buffers=[{}], bufferViews=[], accessors=[], animations=[])
    buffer = Buffer(seed)
    buffer.doc['skins'] = [dict(joints=joints)]
    # Identity retarget. Both races use the standard human-proportioned driver.
    rig = DwarfRig(buffer.doc, buffer.doc, height=((0., 2.), (0., 2.)))
    return buffer, joint_ids, rig, (driver, binary, rest)


def _bake(directory):
    from contextlib import ExitStack
    from covenant_foes import NAMES
    from covenant_foes_portraits import render
    from covenant_foes_verify import validate
    from rebake_sidekick_dwarf_animations import append_animation, sample, write_glb

    catalogue = read(ART / 'catalogue.json')
    seed, joints, rig, weapon = _rig()
    with ExitStack() as resources:
        archives = {}
        for key, folder in [('BL', 'Base Locomotion'), ('SWD', 'Sword Combat')]:
            path, = (DOWNLOADS / 'Characters/Animation' / (folder + ' Pack')).glob('*_SourceFiles_*.zip')
            archives[key] = resources.enter_context(ZipFile(path))

        @cache
        def pose(stem):
            path, _ = fbx_from_zip(archives[stem.split('_')[2]], stem, directory,
                                   'SourceFiles/Animations/Sidekick/')
            return sample(path, rig)

        # Carry the drawn weapon through the unarmed locomotion takes. Keep
        # the chest twist and free arm while taking the grip from the sword idle.
        carry = {rig.joints.index('clavicle_r')}
        for i, parent in enumerate(rig.parents):
            if parent in carry:
                carry.add(i)
        for species, (variant, *_, length) in CAST.items():
            appearance = human_enemy_appearance(species, variant)
            parts, palette, morphs = outfit(catalogue, appearance)
            pieces = [piece for part in parts for piece in _part(part, joints, morphs)]
            pieces.append(_weapon(*weapon, length))
            out = deepcopy(seed)
            channels, nodes = _compact(out, pieces, rig, weapon[2])
            _mesh(out, pieces, palette)
            clips = takes(species, appearance['female'])
            out.doc['asset']['extras'] = dict(source='Synty Sidekick', species=species, clips=clips,
                                              wardrobe=[p['name'] for p in parts])
            idle, _ = pose(clips['Idle'])
            for name, stem in clips.items():
                transforms, fps = pose(stem)
                if name in ('Walk', 'Run'):
                    transforms = transforms.copy()
                    for index in carry:
                        transforms[index] = idle[index, 0]
                    # Sidekick cyclic takes can omit the duplicated end frame.
                    transforms = np.concatenate((transforms, transforms[:, :1]), axis=1)
                append_animation(out.doc, out.bytes, name, nodes, transforms[channels], fps)
            path = directory / f'{species}.glb'
            write_glb(path, out.doc, out.bytes)
            result = validate(path, NAMES)
            render(path).save(path.with_suffix('.png'))
            print(species, result['triangles'], 'triangles', result['bytes'], 'bytes', flush=True)


def stage(directory):
    """Validate all four outfits before replacing any staged POLYGON files.

    The realm stage may hardlink imported files. Never write through them.
    """
    destination = Path(directory)
    destination.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination) as temporary:
        work = Path(temporary)
        run([PYTHON, Path(__file__).resolve(), '--bake', work], check=True)
        for species in CAST:
            for extension in ('.glb', '.png'):
                path = work / (species + extension)
                path.replace(destination / path.name)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bake', type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.bake:
        _bake(args.bake)
    else:
        stage(PREVIEW)
