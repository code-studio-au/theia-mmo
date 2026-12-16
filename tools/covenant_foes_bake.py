"""Bake six authored FBX clips per Covenant foe and join rigid props to one matte skin."""
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
from tempfile import TemporaryDirectory

import bpy
from mathutils import Matrix
import numpy as np
from PIL import Image

from covenant_foes import OUT, PEOPLE, CREATURES, MOTION, VARIANTS, NAMES, creature_names
from covenant_library import read, write, records, properties
from rebake_sidekick_dwarf_animations import TO_Y_UP, write_glb

# metres in the runtime scene. Brutes share the standard hip height in the source FBX.
SCALE = dict(goblin=.93, goblin_chief=1.06, giant=1.78, troll=1.5, demon=1.48,
             werewolf=1.34, zombie=1.44)
# Additional parts share their own character's palette and skin. Local +Y runs along
# the authored prop. The older pirate props were exported in metres with cm metadata.
PROPS = {
    'goblin': ('SM_Wep_Club_01', .90),
    'goblin_chief': ('SM_Wep_Sword_01', .90),
    'pirate': ('SM_Wep_Cutlass_01', 100.),
    'pirate_captain': ('SM_Wep_Cutlass_03', 100.),
    'skeleton': ('SM_Wep_Cutlass_01', 95.),
    'witch': ('SM_Prop_Wand_01', 1.),
    'dark_elf': ('SM_Wep_DarkElf_01', .91),
    'giant': ('SM_Wep_BarbarianGiant_01', .93),
    'troll': ('SM_Wep_Troll_01', .89),
}

# Listed without the animation pack's common A_ prefix and _Sword suffix.
# Each row selects a stance, an attack, then a reaction and knockdown direction.
ACTING = {
    'goblin': (None, 'LightCombo01A', 'L', 'L'),
    'goblin_chief': (None, 'LightCombo01B', 'F', 'B'),
    'pirate': ('Base', 'LightCombo01A', 'F', 'F'),
    'pirate_captain': ('EnergeticStance01', 'LightFencing01', 'R', 'B'),
    'skeleton': ('Menacing01', 'LightCombo01B', 'L', 'R'),
    'werewolf': (None, 'LightCombo01A', 'R', 'L'),
    'witch': (None, 'HeavyStab01', 'L', 'L'),
    'dark_elf': ('Base', 'LightFencing01', 'F', 'F'),
    'giant': (None, 'HeavyCombo01A', 'F', 'B'),
    'troll': (None, 'HeavyCombo01B', 'R', 'R'),
    'demon': (None, 'HeavyStab01', 'F', 'L'),
    'zombie': (None, 'HeavyCombo01A', 'L', 'B'),
}


def motions(files, species):
    stance, attack, hit, death = ACTING[species]
    if species in ('goblin', 'goblin_chief', 'werewolf', 'zombie'):
        gait = [files['gait'][key + '.fbx'] for key in MOTION['gait']]
        if species in ('werewolf', 'zombie'):
            # Long-armed brutes scrape the ground using the short goblin walk.
            gait[1] = files['move']['A_Walk_F_Masc.fbx']
        if species == 'zombie':
            gait[-1] = files['gait']['A_POLY_GBL_Run_F_Stumble_Neut.fbx']
    else:
        keys = VARIANTS['move'] if species in ('witch', 'dark_elf') else MOTION['move']
        gait = [files['move'][key + '.fbx'] for key in keys]
    if stance:
        gait[0] = files['combat'][f'A_Idle_{stance}_Sword.fbx']
    combat = [f'Attack_{attack}', f'Hit_{hit}_React', f'Death_{death}_01']
    return gait + [files['combat'][f'A_{key}_Sword.fbx'] for key in combat]


def by_guid(files):
    folder = next(p for p in next(iter(files.values())).parents if (p / 'extraction.json').exists())
    report = read(folder / 'extraction.json')
    return {row['guid']: files[Path(path).name] for path, row in report['selected'].items()}


def palette(material, lookup):
    (mat,) = (row['fields'] for row in records(material).values() if row['kind'] == 21)
    props = properties(mat['m_SavedProperties']['m_TexEnvs'])
    for name in ('_Albedo_Map', '_MainTex', '_BaseMap'):
        if name in props:
            binding = props[name]
            if binding['m_Scale'] != dict(x=1, y=1) or binding['m_Offset'] != dict(x=0, y=0):
                raise ValueError(f'Unexpected atlas transform in {material}')
            return lookup[binding['m_Texture']['guid']]
    raise ValueError(f'No albedo binding in {material}')


def description(files, species):
    """Resolve active skinned renderers and their actual Unity material GUIDs."""
    if species in CREATURES:
        pack = files['wild']
        model, mat, clips = creature_names(species)
        texture = palette(pack[mat + '.mat'], by_guid(pack))
        if texture.name != mat + '.png':
            raise ValueError(f'{species}: unexpected palette {texture}')
        return pack[model], [], texture, [pack[f] for f in clips]
    slug, prefab = PEOPLE[species]
    pack = files[slug]
    data = records(pack[f'SM_Chr_{prefab}.prefab'])
    lookup = by_guid(pack)
    models, materials, names = set(), set(), []
    for row in data.values():
        if row['kind'] != 137:
            continue
        fields = row['fields']
        obj = data[fields['m_GameObject']['fileID']]['fields']
        if obj['m_IsActive'] and fields['m_Enabled']:
            names.append(obj['m_Name'])
            models.add(lookup[fields['m_Mesh']['guid']])
            materials.add(lookup[fields['m_Materials'][0]['guid']])
    (model,), (material,) = models, materials
    return model, names, palette(material, lookup), motions(files, species)


def load_fbx(path, motion=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path), use_anim=motion, automatic_bone_orientation=False,
                             use_image_search=False, use_custom_props=False)
    return [o for o in bpy.data.objects if o.type == 'ARMATURE'], {
        o.name: o for o in bpy.data.objects if o.type == 'MESH'}


def canonical(bone):
    # Legacy FBX duplicates finger names. Blender, Unity and newer POLYGON FBXs
    # uniquify them differently, so use the owning hand as the side discriminator.
    if bone.name.startswith(('Thumb_', 'Finger_', 'IndexFinger_')):
        (side,) = [p.name[-1] for p in bone.parent_recursive if p.name.startswith('Hand_')]
        return re.match(r'\w+?_\d+', bone.name)[0] + '_' + side
    return bone.name


def hierarchy(rig):
    bones = sorted(rig.data.bones, key=lambda b: len(b.parent_recursive))
    names = [canonical(b) for b in bones]
    if len(set(names)) != len(bones) or not 1 <= len(bones) <= 128:
        raise ValueError('Ambiguous or oversized skeleton')
    parents = [names.index(canonical(b.parent)) if b.parent else -1 for b in bones]
    return bones, names, parents


def world_matrix(rig):
    world = TO_Y_UP @ np.array(rig.matrix_world)
    scale = np.linalg.norm(world[:3, :3], axis=0)
    if not np.allclose(scale, scale[0]) or scale[0] < 1e-6:
        raise ValueError('Expected uniformly scaled skeleton')
    return world, np.diag([1. / scale[0]] * 3 + [1.])


def skeleton(rig):
    bones, names, parents = hierarchy(rig)
    world, units = world_matrix(rig)
    bind = world @ np.array([b.matrix_local for b in bones]) @ units
    return names, parents, bind


@lru_cache(maxsize=1)
def standard_pose(path):
    (rig,), _ = load_fbx(path)
    names, _, bind = skeleton(rig)
    return dict(zip(names, bind))


@lru_cache(maxsize=32)
def sample(path):
    (rig,), _ = load_fbx(path, motion=True)
    bones, names, _ = hierarchy(rig)
    channels = [rig.pose.bones[b.name] for b in bones]
    scene = bpy.context.scene
    first, last = map(round, rig.animation_data.action.frame_range)
    fps = scene.render.fps / scene.render.fps_base
    if not 1 <= last - first <= 6 * fps:
        raise ValueError(f'Unexpected clip duration {path}')
    world, units = world_matrix(rig)
    poses = []
    for frame in range(first, last + 1):
        scene.frame_set(frame)
        if not np.allclose(TO_Y_UP @ np.array(rig.matrix_world), world, atol=1e-5):
            raise ValueError(f'Root motion on animation object {path}')
        poses.append(np.array([b.matrix for b in channels]))
    matrices = world @ np.array(poses) @ units
    return {name: matrices[:, i] for i, name in enumerate(names)}, fps


def retarget(names, parents, bind, poses, standard):
    if not standard:
        # The Golem's destruction and sprint takes contain extra unweighted joints.
        # Sample matching joint frames in world space, preserving the model hierarchy.
        return np.stack([poses[name] for name in names])
    result = []
    for i, name in enumerate(names):
        p = parents[i]
        if name == 'Belly_01':
            desired = result[p] @ np.linalg.solve(bind[p], bind[i])
        elif name in ('Root', 'Hips'):
            desired = poses[name] @ np.linalg.solve(standard[name], bind[i])
        else:
            # Apply the authored rotation relative to the canonical POLYGON T-pose.
            # Reconstruct positions from this skin's proportions, including the
            # broader chest, wrists and shoulders of the large rigs.
            desired = poses[name] @ np.linalg.solve(standard[name], bind[i])
            relative = np.linalg.solve(bind[p], bind[i])
            desired[:, :3, 3] = (result[p] @ relative)[:, :3, 3]
        result.append(desired)
    return np.stack(result)


def attributes(obj, names, mount=None):
    """Split normals and UV seams while retaining normalized four-weight skinning."""
    mesh = obj.data
    mesh.calc_loop_triangles()
    transform = TO_Y_UP @ np.array(obj.matrix_world)
    if mount:
        joint, matrix = mount
        transform = matrix @ transform
    vertices = np.array([v.co for v in mesh.vertices])
    xyz = vertices @ transform[:3, :3].T + transform[:3, 3]
    weight = np.zeros((len(vertices), 4))
    joints = np.zeros((len(vertices), 4), dtype=np.uint16)
    if mount:
        joints[:, 0], weight[:, 0] = names.index(joint), 1.
    else:
        rig = obj.find_armature()
        groups = {group.index: names.index(canonical(rig.data.bones[group.name]))
                  for group in obj.vertex_groups if group.name in rig.data.bones}
        for v in mesh.vertices:
            influences = sorted(((g.weight, groups[g.group]) for g in v.groups
                                 if g.weight > 1e-8 and g.group in groups), reverse=True)
            # Two vertices in this particular source were exported without any
            # groups. Both sit in the near-symmetric front left leg crease.
            if not influences and obj.name == 'Polygonal Treant' and v.index in (255, 256):
                influences = [(.5, names.index('RigLLegFront1')), (.375, names.index('RigPelvis')),
                              (.125, names.index('RigLLegFront2'))]
            if not influences:
                raise ValueError(f'{obj.name}: unweighted vertex {v.index}')
            for i, (value, joint) in enumerate(influences[:4]):
                weight[v.index, i], joints[v.index, i] = value, joint
        weight /= weight.sum(axis=1, keepdims=True)
    uv = np.array([l.uv for l in mesh.uv_layers.active.data])
    uv[:, 1] = 1. - uv[:, 1]
    normals = np.array([n.vector for n in mesh.corner_normals]) @ np.linalg.inv(transform[:3, :3])
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    vi = np.array([l.vertex_index for l in mesh.loops])
    faces = np.array([list(t.loops) for t in mesh.loop_triangles])
    if np.linalg.det(transform[:3, :3]) < 0:
        faces = faces[:, ::-1]
    _, idx, remap = np.unique(np.column_stack([vi, uv, normals.round(6)]), axis=0,
                              return_index=True, return_inverse=True)
    return (xyz[vi[idx]], normals[idx], uv[idx], joints[vi[idx]], weight[vi[idx]]), remap[faces]


def collect(files, species, model, objects, clips, standard):
    (rig,), meshes = load_fbx(model)
    names, parents, bind = skeleton(rig)
    if not objects:
        (name,) = meshes
        objects = [name]
    parts = [attributes(meshes[name], names) for name in objects]
    if species in PROPS:
        asset, scale = PROPS[species]
        path = files[PEOPLE[species][0]][asset + '.fbx']
        # The authored attack defines the palm socket's local frame. Keep the
        # mounted part on the right hand through unsocketed locomotion clips.
        motion, _ = sample(clips[3])
        offset = np.linalg.solve(motion['Hand_R'][0], motion['Prop_R'][0])
        if species in ('giant', 'troll'):
            offset[:3, 3] *= 1.45
        hand = standard['Hand_R'].copy()
        hand[:3, 3] = bind[names.index('Hand_R'), :3, 3]
        mount = hand @ offset @ np.diag([scale] * 3 + [1.])
        _, meshes = load_fbx(path)
        (prop,) = meshes.values()
        parts.append(attributes(prop, names, ('Hand_R', mount)))
    if species == 'goblin_chief':
        _, meshes = load_fbx(files['goblins']['SM_Chr_Attach_Crown_01.fbx'])
        (prop,) = meshes.values()
        mount = np.eye(4)
        mount[:3, 3] = bind[names.index('Head'), :3, 3] + [0, .03, 0]
        parts.append(attributes(prop, names, ('Head', mount)))
    if species == 'werewolf':
        _, meshes = load_fbx(files['lycan']['SM_Werewolf_Tail_01.fbx'])
        mount = np.eye(4)
        mount[:3, 3] = bind[names.index('Hips'), :3, 3] + [0, .04, -.145]
        parts.append(attributes(meshes['SM_Werewolf_Tail_Mesh'], names, ('Hips', mount)))
    arrays = [np.concatenate(row) for row in zip(*(part[0] for part in parts))]
    starts = np.cumsum([0] + [len(part[0][0]) for part in parts])
    faces = np.concatenate([part[1] + start for start, part in zip(starts, parts)])
    poses = {}
    for key, clip in zip(NAMES, clips, strict=True):
        source, fps = sample(clip)
        world = retarget(names, parents, bind, source, standard)
        if key == 'Run' and clip == clips[1]:
            fps *= 1.55
        poses[key] = world, fps
    scale = SCALE.get(species, 1.)
    arrays[0] *= scale
    bind[:, :3, 3] *= scale
    for world, _ in poses.values():
        world[:, :, :3, 3] *= scale
    return names, parents, bind, arrays, faces, poses


def joint_local(world, parents):
    local = world.copy()
    for i, p in enumerate(parents):
        if p >= 0:
            local[i] = np.linalg.solve(world[p], world[i])
    return local


def node(name, matrix):
    pos, rot, scale = Matrix(matrix.tolist()).decompose()
    rot.normalize()
    return dict(name=name, translation=list(pos), rotation=[rot.x, rot.y, rot.z, rot.w],
                scale=list(scale))


def prune(data):
    """Avoid instantiating unused terminal joints in every nearby crowd member."""
    names, parents, bind, arrays, faces, poses = data
    joints, weights = arrays[3:5]
    keep = set(np.unique(joints[weights > 0]).tolist())
    keep.update(i for i, name in enumerate(names)
                if name in ('Head_M', 'Eyes', 'RigHead', 'RigMain'))
    for i in reversed(range(len(names))):
        if i in keep and parents[i] >= 0:
            keep.add(parents[i])
    order = sorted(keep)
    indices = {old: new for new, old in enumerate(order)}
    mapping = np.array([indices.get(i, 0) for i in range(len(names))])
    new_arrays = [*arrays[:3], mapping[joints], weights]
    new_poses = {key: (motion[order], fps) for key, (motion, fps) in poses.items()}
    return ([names[i] for i in order], [indices.get(parents[i], -1) for i in order],
            bind[order], new_arrays, faces, new_poses)


def animation_data(doc, joints, parents, poses, accessor):
    """Only animate channels that differ from bind in at least one take.

    Use the same track set in every clip so no stale transform survives a
    transition. These rigs use rigid joints. Sub-millimetre local scale noise
    in imported FBX samples would otherwise triple the per-frame work.
    """
    tracks, retain = {}, set()
    for key, (world, _) in poses.items():
        local = joint_local(world, parents)
        if (np.max(np.abs(np.linalg.det(local[:, :, :3, :3]) - 1.)) > .0003
                or not np.isfinite(local).all()):
            raise ValueError(f'Unexpected bone scaling in {key}')
        entries = tracks[key] = {}
        for j, transforms in zip(joints, local):
            rotations = np.array([Matrix(m.tolist()).to_quaternion() for m in transforms])
            rotations = rotations[:, [1, 2, 3, 0]]
            rotations /= np.linalg.norm(rotations, axis=1, keepdims=True)
            # Ensure quaternion interpolation follows the short arc.
            signs = np.sum(rotations[:-1] * rotations[1:], axis=1) < 0
            rotations[1:] *= np.cumprod(np.where(signs, -1., 1.))[:, None]
            if rotations[0] @ doc['nodes'][j]['rotation'] < 0:
                rotations *= -1.
            for path, values in (('translation', transforms[:, :3, 3]), ('rotation', rotations)):
                entries[(j, path)] = values
                if np.max(np.abs(values - doc['nodes'][j][path])) > .00002:
                    retain.add((j, path))
    report = {}
    for key, (world, fps) in poses.items():
        frames = world.shape[1]
        clock = accessor(np.arange(frames) / fps, 'SCALAR', bounds=True)
        zero = None
        channels, samplers = [], []
        for j, path in sorted(retain):
            values = tracks[key][j, path]
            times = clock
            if np.max(np.abs(values - values[0])) < .00001:
                if zero is None:
                    zero = accessor([0.], 'SCALAR', bounds=True)
                values, times = values[:1], zero
            output = accessor(values, 'VEC4' if path == 'rotation' else 'VEC3')
            channels.append(dict(sampler=len(samplers), target=dict(node=j, path=path)))
            samplers.append(dict(input=times, output=output))
        doc['animations'].append(dict(name=key, channels=channels, samplers=samplers))
        report[key] = dict(frames=frames, fps=fps, seconds=(frames-1) / fps, channels=len(channels))
    return report


def encode(species, texture, data, target):
    names, parents, bind, arrays, faces, poses = prune(data)
    doc = dict(asset=dict(version='2.0', generator='Theia Covenant foes'), scene=0,
               scenes=[dict(nodes=[0])], nodes=[dict(name='Appearance', children=[1]),
                                                dict(name='Body', mesh=0, skin=0)],
               buffers=[{}], accessors=[], bufferViews=[], animations=[])
    binary = bytearray()

    def view(payload):
        result = len(doc['bufferViews'])
        doc['bufferViews'].append(dict(buffer=0, byteOffset=len(binary), byteLength=len(payload)))
        binary.extend(payload)
        binary.extend(bytes(-len(binary) % 4))
        return result

    def accessor(values, kind, integer=False, bounds=False):
        if not np.isfinite(values).all() or integer and not (0 <= values.min() <= values.max() < 65535):
            raise ValueError(f'Invalid vertex or index data for {species}')
        values = np.asarray(values, dtype='<u2' if integer else '<f4')
        entry = dict(bufferView=view(values.tobytes()), componentType=5123 if integer else 5126,
                     count=len(values), type=kind)
        if bounds:
            entry.update(min=np.atleast_1d(values.min(0)).tolist(), max=np.atleast_1d(values.max(0)).tolist())
        doc['accessors'].append(entry)
        return len(doc['accessors']) - 1

    image = Image.open(texture).convert('RGB')
    image.thumbnail((1024, 1024), Image.Resampling.LANCZOS)
    buffer = BytesIO()
    image.save(buffer, 'PNG')
    doc['images'] = [dict(bufferView=view(buffer.getvalue()), mimeType='image/png')]
    doc['textures'] = [dict(source=0)]
    doc['materials'] = [dict(name=texture.stem, pbrMetallicRoughness=dict(
        baseColorTexture=dict(index=0), roughnessFactor=.84, metallicFactor=0.))]
    attr = {name: accessor(values, kind, name == 'JOINTS_0', name == 'POSITION')
            for name, values, kind in zip(('POSITION', 'NORMAL', 'TEXCOORD_0', 'JOINTS_0', 'WEIGHTS_0'),
                                          arrays, ('VEC3', 'VEC3', 'VEC2', 'VEC4', 'VEC4'))}
    primitive = dict(attributes=attr, material=0, indices=accessor(faces.ravel(), 'SCALAR', True))
    doc['meshes'] = [dict(name=species, primitives=[primitive])]
    joints = list(range(2, len(names) + 2))
    for i, (name, matrix) in enumerate(zip(names, joint_local(bind, parents))):
        owner = joints[parents[i]] if parents[i] >= 0 else 0
        doc['nodes'][owner].setdefault('children', []).append(joints[i])
        doc['nodes'].append(node(name, matrix))
    inv = accessor(np.linalg.inv(bind).transpose(0, 2, 1), 'MAT4')
    doc['skins'] = [dict(joints=joints, inverseBindMatrices=inv)]
    report = animation_data(doc, joints, parents, poses, accessor)
    write_glb(target, doc, binary)
    return dict(species=species, file=target.name, texture=texture.name,
                triangles=len(faces), vertices=len(arrays[0]), joints=len(joints), clips=report)


def bake(files, species):
    model, names, texture, clips = description(files, species)
    standard = standard_pose(files['combat']['PolygonSyntyCharacter.fbx']) if species in PEOPLE else {}
    data = collect(files, species, model, names, clips, standard)
    with TemporaryDirectory(dir=OUT) as temp:
        target = Path(temp) / (species + '.glb')
        report = encode(species, texture, data, target)
        report.update(model=model.name, objects=names, source_clips=[f.name for f in clips],
                      bytes=target.stat().st_size, sha256=sha256(target.read_bytes()).hexdigest())
        target.replace(OUT / target.name)
    write(OUT / (species + '.json'), report)
    print(f"{species} {report['bytes']:,} bytes {report['triangles']:,} triangles", flush=True)
    return report
