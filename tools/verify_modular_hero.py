#!/usr/bin/env python3
"""Check full catalogue coverage, skin weights and animated geometry in the exported GLB."""
import argparse
import json
from pathlib import Path
import numpy as np
from character_appearance import CATALOGUE_FIELDS, default_values, selected_parts
from verify_synty_character import read, accessor, tracks, world


def verify(directory):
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
    (directory.parent/'asset-verification.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('directory',type=Path)
    verify(parser.parse_args().directory)
