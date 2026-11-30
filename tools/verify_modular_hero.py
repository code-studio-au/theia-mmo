#!/usr/bin/env python3
"""Check full catalogue coverage, skin weights and animated geometry in the exported GLB."""
import argparse
import json
from pathlib import Path
import numpy as np
from character_appearance import CATALOGUE_FIELDS, default_values, selected_parts
from verify_synty_character import read, accessor, tracks, world


def verify_appearance_payload(baseline, candidate):
    """Prove an animation refresh can reuse the existing appearance thumbnails."""
    for name in ('character.glb', 'character-variants.glb'):
        old, old_binary = read(baseline/name)
        new, new_binary = read(candidate/name)
        for field in ('scenes', 'scene', 'nodes', 'skins', 'meshes', 'images',
                      'materials', 'textures', 'samplers'):
            assert old.get(field) == new.get(field), (name, field)
        indices = {skin['inverseBindMatrices'] for skin in old['skins']}
        for mesh in old['meshes']:
            for primitive in mesh['primitives']:
                indices.add(primitive['indices'])
                indices.update(primitive['attributes'].values())
                for target in primitive.get('targets', []):
                    indices.update(target.values())
        for index in indices:
            np.testing.assert_array_equal(accessor(old, old_binary, index),
                                          accessor(new, new_binary, index),
                                          err_msg=f'{name} appearance accessor {index}')
        for image in old['images']:
            index = image['bufferView']
            def pixels(document, binary):
                view = document['bufferViews'][index]
                start = view.get('byteOffset', 0)
                return binary[start:start+view['byteLength']]
            assert pixels(old, old_binary) == pixels(new, new_binary), (name, 'image', index)


def verify_animation_transfer(animation_source, document, binary):
    source, source_binary = read(animation_source)
    source_joints = {source['nodes'][i]['name']: i for i in source['skins'][0]['joints']}
    target_joints = {document['nodes'][i]['name']: i for i in document['skins'][0]['joints']}
    assert source_joints.keys() - target_joints.keys() == {'Jaw'}
    common_joints = sorted(source_joints.keys() & target_joints.keys())
    source_indices = [source_joints[name] for name in common_joints]
    target_indices = [target_joints[name] for name in common_joints]
    source_rest = world(source)
    target_rest = world(document)
    source_bind = np.linalg.inv([source_rest[i] for i in source_indices])
    target_bind = np.linalg.inv([target_rest[i] for i in target_indices])
    source_clips = {clip['name']: clip for clip in source['animations']}
    assert source_clips.keys() == {clip['name'] for clip in document['animations']}
    maximum = 0.
    samples = 0
    for clip in document['animations']:
        source_curves = tracks(source, source_binary, source_clips[clip['name']])
        target_curves = tracks(document, binary, clip)
        times = sorted({float(time) for _, _, keys, _, _ in source_curves for time in keys})
        assert abs(max(times) - max(float(keys[-1]) for _, _, keys, _, _ in target_curves)) < 1e-5
        for time in times:
            source_pose = world(source, source_curves, time)
            target_pose = world(document, target_curves, time)
            expected = np.array([source_pose[i] for i in source_indices]) @ source_bind
            actual = np.array([target_pose[i] for i in target_indices]) @ target_bind
            error = float(np.max(np.abs(actual - expected)))
            assert error < .0005, (clip['name'], time, error)
            maximum = max(maximum, error)
            samples += 1
    return dict(source_pose_frames=samples, shared_joints=len(common_joints),
                maximum_world_deformation_matrix_error=maximum)


def verify(directory, baseline=None, animation_source=None):
    if baseline is not None:
        verify_appearance_payload(baseline, directory)
    report=json.loads((directory/'modular-hero.json').read_text())
    document,binary=read(directory/'character-variants.glb')
    wanted={p for f in CATALOGUE_FIELDS for row in f['parts'] for p in row if p}
    meshes={n['name']:n for n in document['nodes'] if 'mesh' in n}
    assert set(meshes)==wanted==set(report['parts']) and len(wanted)==720
    assert report['catalogue_schema']==2 and report['max_influences']<=4
    assert {a['name'] for a in document['animations']}==set(report['clips'])
    assert len(document['skins'])==1
    skeleton=document['skins'][0]
    inverse=accessor(document,binary,skeleton['inverseBindMatrices'])
    assert len(skeleton['joints'])==65
    inputs=[]
    for name,node in meshes.items():
        assert node['skin']==0
        primitives=document['meshes'][node['mesh']]['primitives']
        assert len(primitives)==1
        attributes=primitives[0]['attributes']
        position=accessor(document,binary,attributes['POSITION'])
        joints=accessor(document,binary,attributes['JOINTS_0'])
        weights=accessor(document,binary,attributes['WEIGHTS_0'])
        assert len(position)>0 and np.max(joints)<65 and np.all(weights>=0)
        assert np.max(np.abs(weights.sum(axis=1)-1))<1e-5
        assert np.max(np.count_nonzero(weights>1e-8,axis=1))<=4
        indices=accessor(document,binary,primitives[0]['indices'])
        assert int(indices.max())<len(position)
        inputs.append((name,np.column_stack([position,np.ones(len(position))]),joints,weights))
    samples=0
    for animation in document['animations']:
        curves=tracks(document,binary,animation)
        end=max(float(c[2][-1]) for c in curves)
        for moment in (0,end*.37,end*.73,end):
            matrices=world(document,curves,moment)
            skin=np.array([matrices[j]@inv for j,inv in zip(skeleton['joints'],inverse)])
            for name,position,joints,weights in inputs:
                posed=np.einsum('nkij,nj,nk->ni',skin[joints],position,weights)
                assert np.isfinite(posed).all(),name
                assert np.abs(posed[:,:3]).max()<10,(name,animation['name'])
            samples+=1
    default,_=read(directory/'character.glb')
    assert {n['name'] for n in default['nodes'] if 'mesh' in n}==set(selected_parts(default_values()))
    result=dict(parts=len(meshes),clips=len(document['animations']),animated_samples_per_part=samples,joints=65,all_weights_normalized=True,all_geometry_finite_and_bounded=True)
    if baseline is not None:
        result['appearance_payload_matches_baseline'] = True
    if animation_source is not None:
        result['animation_transfer'] = verify_animation_transfer(animation_source, document, binary)
    (directory.parent/'asset-verification.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('directory',type=Path)
    parser.add_argument('--appearance-baseline', type=Path)
    parser.add_argument('--animation-source', type=Path)
    args = parser.parse_args()
    verify(args.directory, args.appearance_baseline, args.animation_source)
