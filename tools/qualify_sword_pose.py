#!/usr/bin/env python3
"""Check the live sword pose through X11 input to an owned local playtest."""
import argparse
import json
import math
import os
from pathlib import Path
import time

from qualify_world_input_os import Desktop, capture_ready, owned_window, wait


def qualify(session, combo=False, three_rolls=False, auto_recovery=False):
    evidence = session / 'input'
    def state():
        status = json.loads((session / 'status.json').read_text())
        if status['state'] != 'running':
            raise RuntimeError(f'Playtest stopped. See {session / "game.log"}')
        return json.loads((evidence / 'input-os.json').read_text())

    def observe(predicate, seconds=15):
        def check():
            value = state()
            return value if predicate(value) else None
        return wait(check, seconds)

    ready = observe(lambda s: s['connected'] and s['loading']['phase'] == 'Playing'
                    and s.get('sword_pose') is not None, 100)
    process = Path(f'/proc/{ready["pid"]}')
    assert (process / 'exe').resolve() == session / 'binaries/theia-client'
    launcher_pid = json.loads((session / 'status.json').read_text())['launcher_pid']
    assert f'PPid:\t{launcher_pid}\n' in (process / 'status').read_text()
    width, height, scale = ready['window']
    window = wait(lambda: owned_window(ready['pid']))
    desktop = Desktop(os.environ.get('DISPLAY', ':0'))
    desktop.focus(window)

    def click(point, button=1):
        desktop.click(window, point, scale, button)

    def frame():
        s = state()
        actor = next(a for a in s['player_locomotion']['actors'] if a['local'])
        return {**s['sword_pose'], 'base': actor['clip'], 'phase': actor['base_time'],
                'authority_facing': s['classic_facing'], 'at': time.monotonic(),
                'ability_events': s['combat']['ability_events'], 'enemy_health': s['enemy_health'],
                'ability_damage': s['combat']['last_ability_health_lost'],
                'ability_outcomes': s['combat']['ability_outcomes']['special']}

    def delta():
        s = state()
        feet = s['correction']['authority_feet']
        return [a-b for a,b in zip(s['enemy_global'], feet)]

    def wrapped(a):
        return math.atan2(math.sin(a), math.cos(a))

    def face():
        for _ in range(8):
            x, _, z = delta()
            goal = math.atan2(-x, -z)
            if abs(wrapped(goal - state()['classic_facing']*math.tau/65536)) < .075:
                return
            desktop.move(window, [width*.57, height*.46], scale)
            desktop.button(3, True)
            try:
                amount = round(max(-400, min(400, -wrapped(goal-state()['camera_angles'][0])/.004)))
                desktop.look(amount, 0)
            finally:
                desktop.button(3, False)
            time.sleep(.21)
        raise AssertionError('Could not face the hostile with the normal controls')

    def capture(name):
        pending = evidence / 'input-os.png'
        pending.unlink(missing_ok=True)
        (evidence / 'capture.request').write_text(name + '\n')
        wait(lambda: capture_ready(pending))
        pending.rename(evidence / (name + '.png'))

    try:
        if not ready['sword_equipped']:
            if not ready['inventory_open']:
                desktop.key('i')
            click(observe(lambda s: s['sword_slot_screen'])['sword_slot_screen'], 3)
            option = observe(lambda s: s['inventory_context']['actions'].get('Equip'))
            click(option['inventory_context']['actions']['Equip'])
            observe(lambda s: s['sword_equipped'])
            desktop.key('Escape')
        for _ in range(40):
            face()
            x, _, z = delta()
            d = math.hypot(x, z)
            if d < 2.35:
                break
            desktop.hold_key('w', min(.35, max(.035, (d-2.05)/5.)))
            time.sleep(.2)
        else:
            raise AssertionError('Cannot approach the hostile')
        desktop.key('Tab')
        selected = observe(lambda s: s['selected_hostile'] is not None)
        base = frame()
        assert base['base'] == 'SwordIdle' and base['phase'] is not None, base
        strikes = selected['attack_animation']['local_starts']
        desktop.key('2')
        observe(lambda s: s['attack_animation']['local_starts'] > strikes)
        samples = []
        until = time.monotonic() + (3.6 if combo else 1.15)
        screenshot_requested = False
        while time.monotonic() < until:
            value = frame()
            samples.append(value)
            if value['strike'] is not None and not value['fading'] and not screenshot_requested:
                (evidence/'capture.request').write_text('sword-slash\n')
                screenshot_requested = True
            time.sleep(.035)
        assert screenshot_requested
        shot = evidence/'input-os.png'
        wait(lambda: capture_ready(shot))
        shot.rename(evidence/'sword-slash.png')
        assert all(s['base'] == 'SwordIdle' for s in [base, *samples]), samples
        assert all(s['authority_facing'] == base['authority_facing'] for s in samples)
        active = [s for s in samples if s['strike'] is not None and not s['fading']]
        recover = [s for s in samples if s['strike'] is None and s['fading']]
        assert len({s['strike_time'] for s in active}) >= 3, active
        assert all(s['strike_time'] is not None for s in active)
        assert {s['strike_clip'] for s in active} == {'SwordCombo' if combo else 'SwordAttack'}
        if combo:
            for start, end in zip((0., 25/30, 46/30, 69/30), (25/30, 46/30, 69/30, 92/30)):
                assert any(start <= s['strike_time'] < end for s in active), (start, end)
            assert state()['combat']['started'] == selected['combat']['started'] + 1
            assert {s['strike'] for s in active} == {active[0]['strike']}
        strikes = []
        if three_rolls:
            previous = base['ability_events']
            for sample in samples:
                if sample['ability_events'] != previous:
                    assert sample['ability_events'] == previous + 1, sample
                    strikes.append(sample)
                    previous = sample['ability_events']
            assert len(strikes) == 3, strikes
            assert all(abs(s['strike_time'] - impact) < .27
                       for s, impact in zip(strikes, (.43, 1.08, 1.96))), strikes
            assert state()['combat']['event_gaps'] == 0
        assert all(set(s['head_and_neck_local']) in ({'Head', 'Neck'}, {'head', 'neck_01'})
                   for s in active), active
        head_positions = [s['head_x_metres'] for s in active if s['strike_time'] < .8]
        head_travel = max(head_positions) - min(head_positions)
        if not combo:
            assert head_travel < .16, (head_travel, head_positions)
        assert recover and any(0. <= s['blend'] < 1. for s in recover), samples
        assert samples[-1]['strike'] is None and not samples[-1]['fading']
        # Observe the running locomotion phase instead of a reset to frame zero.
        assert samples[0]['phase'] - base['phase'] < .55
        times = [s['phase'] for s in samples]
        assert all(t is not None for t in times)
        assert max(abs(b-a) for a,b in zip(times, times[1:]) if b>=a) < .35, times

        before = state()
        enemy = observe(lambda s: s['enemy_screen'])['enemy_screen']
        for dx,dy in [(20,-25),(-20,-25),(0,-30),(0,0),(35,0),(-35,0)]:
            click([enemy[0]+dx,enemy[1]+dy],3)
            time.sleep(.13)
            if state()['autoattack']['phase'] != 'Idle':
                break
        ordinary = observe(lambda s: s['autoattack']['swings'] > before['autoattack']['swings']
                           and s['sword_pose']['strike'] is not None)
        desktop.key_state('q', True)
        try:
            moving = wait(lambda: (s if s['base'] == 'RunLeft' and s['strike'] is not None else None)
                          if (s := frame()) else None, 5)
        finally:
            desktop.key_state('q', False)
        assert moving['strike_clip'] == 'SwordAttack', moving
        desktop.key('BackSpace')
        auto_samples = []
        if auto_recovery:
            deadline = time.monotonic() + 2.
            while time.monotonic() < deadline:
                sample = frame()
                auto_samples.append(sample)
                if sample['strike'] is None and not sample['fading']:
                    break
                time.sleep(.035)
            assert any(s['strike_clip'] == 'SwordAttack' and s['strike_time'] > 1.3
                       for s in auto_samples), auto_samples
            assert any(s['strike'] is None and s['fading'] for s in auto_samples), auto_samples
        observe(lambda s: s['sword_pose']['strike'] is None and not s['sword_pose']['fading'])
        capture('sword-ready')
        report = {
            'passed':True,'adapter':ready['adapter'],'standing_before':base,
            'stationary_samples':samples,'recovery_samples':len(recover),
            'head_lateral_travel_metres':head_travel,
            'moving_strike':moving,'server_swing':ordinary['autoattack'],
            'auto_samples':auto_samples,
            'server_slash_starts':state()['combat']['started'],
            'pose_samples':state()['attack_animation']['samples'],
            'resolved_combo_swings':strikes,
        }
        (evidence/'sword-pose-report.json').write_text(json.dumps(report,indent=2)+'\n')
        print(f'Passed {session.name}: checked Slash and recovery, captured animated joints and preserved strafe during a basic swing',flush=True)
    finally:
        desktop.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('session', type=Path)
    parser.add_argument('--combo', action='store_true')
    parser.add_argument('--three-rolls', action='store_true')
    parser.add_argument('--auto-recovery', action='store_true')
    args = parser.parse_args()
    qualify(args.session.resolve(), args.combo or args.three_rolls, args.three_rolls, args.auto_recovery)
