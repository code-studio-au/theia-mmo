"""Retain Polyperfect's authored Idle, Walk and Run takes for neutral Covenant animals."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
from mathutils import Matrix, Quaternion
import numpy as np

from covenant_foes import FAUNA, WILDLIFE, NAMES, stage
from covenant_foes_bake import (attributes, by_guid, encode, hierarchy, joint_local, load_fbx, palette,
                                skeleton, world_matrix)
from covenant_library import write
from unity_scene import load_yaml

# name of FBX containing the authored tracks, Idle take and conversion to world metres.
MODELS = {
    'deer': ('Deer_Animation.fbx', 'deer_idle breath', .88),
    'boar': ('Boar Animation.fbx', 'Boar_Idle Breathing', 12.0),
    'goat': ('Goat animation.fbx', 'Goat_Idle Breath', 1.0),
    'hen': ('Hen.fbx', 'Hen_Idle breath', .82),
    'sheep': ('Sheep.fbx', 'Sheep_Idle', 1.0),
    'squirrel': ('Squirrel animation.fbx', 'Squirrel_Idle', 1.65),
    'reindeer': ('Reindeer_Animation.fbx', 'Reindeer_Idle', 1.03),
}


def close_loop(poses, parents, length):
    """Ease out the authored reindeer antler and hoof discontinuities."""
    local = joint_local(poses, parents)
    identity = Quaternion()
    for index, track in enumerate(local):
        start = Matrix(track[0].tolist()).to_quaternion()
        end = Matrix(track[-1].tolist()).to_quaternion()
        correction = start @ end.inverted()
        offset = track[0, :3, 3] - track[-1, :3, 3]
        for t, matrix in zip(np.linspace(0., 1., length), track[-length:]):
            weight = t * t * (3. - 2. * t)
            rotation = identity.slerp(correction, weight)
            matrix[:3, :3] = np.array(rotation.to_matrix()) @ matrix[:3, :3]
            matrix[:3, 3] += offset * weight
        parent = parents[index]
        poses[index] = poses[parent] @ track if parent >= 0 else track


def sample_takes(path, names, parents, species):
    (rig,), _ = load_fbx(path, True)
    scene = bpy.context.scene
    bones, channels, _ = hierarchy(rig)
    if set(channels) != set(names):
        raise ValueError(f'{species} animation hierarchy differs from its rig')
    lookup = dict(zip(channels, bones))
    joints = [rig.pose.bones[lookup[key].name] for key in names]
    for obj in bpy.data.objects:
        obj.animation_data_clear()
    rig.animation_data_create()
    scene.frame_set(0)
    world, units = world_matrix(rig)
    poses, spans = {}, {}
    if species == 'reindeer':
        # These three takes are defined in Unity's ModelImporter. The FBX exports
        # a single timeline, with one extra frame added by Blender's importer.
        metadata = load_yaml(Path(str(path) + '.meta').read_text())['ModelImporter']
        cuts = {clip['name']: clip for clip in metadata['animations']['clipAnimations']}
    for key in NAMES[:3]:
        stem = MODELS[species][1] if key == 'Idle' else species.title() + '_' + key
        take = 'Take 001' if species == 'reindeer' else stem
        (action,) = (a for a in bpy.data.actions
                     if a.name.casefold().startswith(f'{rig.name}|{take}|'.casefold()))
        rig.animation_data.action = action
        rig.animation_data.action_slot = action.slots[0]
        first, last = map(round, action.frame_range)
        if species == 'reindeer':
            clip = cuts[stem]
            if clip['takeName'] != take or not clip['loopTime']:
                raise ValueError(f'Unexpected Reindeer take {stem}')
            first, last = clip['firstFrame'] + 1, clip['lastFrame'] + 1
            if key == 'Walk':
                # The cyclic sample lies one frame beyond the prefab's walk cut.
                last += 1
        fps = scene.render.fps / scene.render.fps_base
        if not 1 <= last - first <= 360:
            raise ValueError(f'Unexpected {species} clip range {first}..{last}')
        fps = max(fps, (last-first) / 5.95)
        samples = []
        for frame in range(first, last + 1):
            scene.frame_set(frame)
            samples.append(np.array([bone.matrix for bone in joints]))
        result = (world @ np.array(samples) @ units).transpose((1, 0, 2, 3))
        # Keep lateral sway and footfall, removing net travel through the loop.
        span = result[0, -1, :3, 3] - result[0, 0, :3, 3]
        span[1] = 0.
        result[:, :, :3, 3] -= np.linspace(np.zeros(3), span, last - first + 1)
        if species == 'reindeer':
            close_loop(result, parents, 18 if key == 'Idle' else 5)
        poses[key] = result, fps
        spans[key] = dict(take=take, frames=[first, last], horizontal_delta=span.tolist())
    return poses, spans


def fauna(files, species):
    motion = files[MODELS[species][0]]
    model = files['Reindeer_Rig.fbx'] if species == 'reindeer' else motion
    texture = palette(files[species.title() + '.mat'], by_guid(files))
    (rig,), meshes = load_fbx(model)
    (mesh,) = meshes.values()
    names, parents, bind = skeleton(rig)
    arrays, faces = attributes(mesh, names)
    poses, spans = sample_takes(motion, names, parents, species)
    scale = MODELS[species][2]
    arrays[0][:] *= scale
    bind[:, :3, 3] *= scale
    for world, _ in poses.values():
        world[:, :, :3, 3] *= scale
    FAUNA.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=FAUNA) as temp:
        target = Path(temp) / (species + '.glb')
        report = encode(species, texture, (names, parents, bind, arrays, faces, poses), target)
        report.update(model=model.name, source_clips=spans, bytes=target.stat().st_size,
                      sha256=sha256(target.read_bytes()).hexdigest())
        target.replace(FAUNA / target.name)
    write(FAUNA / (species + '.json'), report)
    print(f"{species} {report['bytes']:,} bytes {report['triangles']:,} triangles", flush=True)
    return report


if __name__ == '__main__':
    _, data = stage('fauna')
    for kind in WILDLIFE:
        fauna(data, kind)
