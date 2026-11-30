#!/usr/bin/env python3
"""Compare live upper-body sword attacks and lower-body gaits to source curves."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from static_geometry import local_matrix
from verify_synty_character import read, tracks
from verify_player_grip import poses


def verify(asset, folder):
    document, binary = read(asset)
    curves = {a['name']: tracks(document, binary, a) for a in document['animations']}
    nodes = document['nodes']
    spine = [i for i, n in enumerate(nodes) if n.get('name') == 'Spine_01']
    assert len(spine) == 1
    indices = list(spine)
    for i in indices:
        indices.extend(nodes[i].get('children', []))
    upper = {nodes[i]['name'] for i in indices}
    reports = {}
    for peer, local in [('A', True), ('B', False)]:
        report = json.loads((folder/peer/'melee.json').read_bytes())
        metrics = report['attacks']
        assert report['passed'] and metrics['available'] and len(metrics['samples']) <= 8
        results = {}
        for observation in metrics['samples']:
            if observation['local'] != local:
                continue
            name = observation['clip']
            base = poses(document, curves[name], observation['base_time'])
            strike = poses(document, curves[observation.get('attack_clip', 'SwordAttack')], observation['attack_time'])
            upper_error = lower_error = 0.
            changed = 0
            assert {'Hand_R', 'Prop_R', 'Hips', 'UpperLeg_R', 'UpperLeg_L'} <= observation['bones'].keys()
            for bone, actual in observation['bones'].items():
                expected = strike[bone] if bone in upper else base[bone]
                error = float(np.max(abs(local_matrix(actual)-local_matrix(expected))))
                if bone in upper:
                    upper_error = max(upper_error, error)
                    changed += int(np.max(abs(local_matrix(strike[bone])-local_matrix(base[bone]))) > .01)
                else:
                    lower_error = max(lower_error, error)
            assert upper_error < .002, (peer, name, 'upper body', upper_error)
            assert lower_error < .002, (peer, name, 'hips/legs/root', lower_error)
            assert changed >= 3, (peer, name, 'Attack indistinguishable from base gait')
            results[name] = {'upper_local_matrix_error': upper_error,
                             'lower_local_matrix_error': lower_error,
                             'changed_upper_targets': changed,
                             'bones': len(observation['bones']),
                             'base_time': observation['base_time'],
                             'attack_time': observation['attack_time']}
        assert {'Walk', 'Run'} <= results.keys() and {'Idle', 'SwordIdle'} & results.keys(), (peer, results)
        reports[peer] = results
    result = {'passed': True, 'asset_sha256': hashlib.sha256(asset.read_bytes()).hexdigest(),
              'peers': reports, 'scope': 'Actual local and remote native poses with authored upper body, original gait below the spine and the adjusted spine omitted'}
    (folder/'attack-verification.json').write_text(json.dumps(result, indent=2)+'\n')
    return result


def verify_directional(asset, folder):
    document, binary = read(asset)
    curves = {a['name']: tracks(document, binary, a) for a in document['animations']}
    nodes = document['nodes']
    indices = [i for i, n in enumerate(nodes) if n.get('name') == 'Spine_01']
    assert len(indices) == 1
    for i in indices:
        indices.extend(nodes[i].get('children', []))
    upper = {nodes[i]['name'] for i in indices}
    reports = {}
    for peer, local in [('owner', True), ('observer', False)]:
        trace = json.loads((folder/peer/'input-os.json').read_bytes())
        metrics = trace['attack_animation']
        assert metrics['available'] and len(metrics['samples']) <= 36
        results = {}
        for observation in metrics['samples']:
            if observation['local'] != local:
                continue
            name = observation['clip']
            base = poses(document, curves[name], observation['base_time'])
            strike = poses(document, curves[observation.get('attack_clip', 'SwordAttack')], observation['attack_time'])
            upper_error = lower_error = 0.
            assert {'Hand_R', 'Prop_R', 'Hips', 'UpperLeg_R', 'UpperLeg_L'} <= observation['bones'].keys()
            for bone, actual in observation['bones'].items():
                expected = strike[bone] if bone in upper else base[bone]
                error = float(np.max(abs(local_matrix(actual)-local_matrix(expected))))
                if bone in upper:
                    upper_error = max(upper_error, error)
                else:
                    lower_error = max(lower_error, error)
            assert upper_error < .002, (peer, name, 'upper body', upper_error)
            assert lower_error < .002, (peer, name, 'hips/legs/root', lower_error)
            results[name] = dict(upper_local_matrix_error=upper_error, lower_local_matrix_error=lower_error,
                                 bones=len(observation['bones']), base_time=observation['base_time'],
                                 attack_time=observation['attack_time'])
        assert 'RunBack' in results, (peer, results)
        reports[peer] = results
    result = dict(passed=True, asset_sha256=hashlib.sha256(asset.read_bytes()).hexdigest(), peers=reports,
                  scope='Actual native local/remote sword strike: settled authored upper body and independent RunBack lower body, procedurally adjusted lower spine omitted')
    (folder/'attack-directional-verification.json').write_text(json.dumps(result, indent=2)+'\n')
    return result


def verify_neck(asset, folder):
    document, binary = read(asset)
    native = json.loads((folder/'sword-pose-report.json').read_bytes())
    assert native['passed']
    samples = [s for s in native['stationary_samples'] if s['strike'] is not None and not s['fading']]
    assert len({s['strike_time'] for s in samples}) >= 3
    clip, = {s.get('strike_clip', 'SwordAttack') for s in samples}
    animation = next(a for a in document['animations'] if a['name'] == clip)
    curves = tracks(document, binary, animation)
    joints = set(samples[0]['head_and_neck_local'])
    assert joints in ({'Head', 'Neck'}, {'head', 'neck_01'})
    errors = dict.fromkeys(sorted(joints), 0.)
    for sample in samples:
        expected = poses(document, curves, sample['strike_time'])
        assert set(sample['head_and_neck_local']) == joints
        for joint, actual in sample['head_and_neck_local'].items():
            error = float(np.max(abs(local_matrix(actual)-local_matrix(expected[joint]))))
            errors[joint] = max(errors[joint], error)
    assert max(errors.values()) < .002, errors
    result = dict(passed=True, clip=clip, samples=len(samples), max_local_matrix_error=errors,
                  asset_sha256=hashlib.sha256(asset.read_bytes()).hexdigest())
    rig_joints = {document['nodes'][i]['name'] for i in document['skins'][0]['joints']}
    if clip == 'SwordCombo':
        observation = next(s for s in native['pose_samples'] if s['local'] and s['attack_clip'] == clip)
        source_pose = poses(document, curves, observation['attack_time'])
        actual_pose = observation['bones']
        assert rig_joints - {'spine_01'} <= actual_pose.keys()
        joint_errors = [float(np.max(abs(local_matrix(actual_pose[j])-local_matrix(source_pose[j]))))
                        for j in rig_joints & actual_pose.keys()]
        assert max(joint_errors) < .002, max(joint_errors)
        result['full_body'] = dict(joints=len(joint_errors), max_local_matrix_error=max(joint_errors))
    if native.get('auto_samples'):
        animation = next(a for a in document['animations'] if a['name'] == 'SwordAttack')
        auto_curves = tracks(document, binary, animation)
        samples = [s for s in native['auto_samples'] if s['strike_clip'] == 'SwordAttack' and not s['fading']]
        assert len({s['strike_time'] for s in samples}) >= 3
        observation = next(s for s in native['pose_samples'] if s['local'] and s['attack_clip'] == 'SwordAttack')
        expected = poses(document, auto_curves, observation['attack_time'])
        actual = observation['bones']
        assert rig_joints <= actual.keys()
        errors = [float(np.max(abs(local_matrix(actual[j])-local_matrix(expected[j])))) for j in rig_joints]
        for sample in samples:
            expected = poses(document, auto_curves, sample['strike_time'])
            errors.extend(float(np.max(abs(local_matrix(actual_joint)-local_matrix(expected[joint]))))
                          for joint, actual_joint in sample['head_and_neck_local'].items())
        assert max(errors) < .002, max(errors)
        result['auto_attack'] = dict(joints=len(rig_joints), sampled_frames=len(samples),
                                     max_local_matrix_error=max(errors))
    (folder/'neck-source-verification.json').write_text(json.dumps(result, indent=2)+'\n')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('asset', type=Path)
    parser.add_argument('folder', type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--directional-os', action='store_true')
    mode.add_argument('--neck-os', action='store_true')
    args = parser.parse_args()
    verifier = verify
    if args.directional_os:
        verifier = verify_directional
    elif args.neck_os:
        verifier = verify_neck
    print(json.dumps(verifier(args.asset, args.folder), indent=2))
