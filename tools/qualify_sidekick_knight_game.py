#!/usr/bin/env python3
"""Check a running private Knight playtest through owned X11 input."""
import argparse
import json
import math
import os
from pathlib import Path
import time

from qualify_world_input_os import Desktop, capture_ready, owned_window, wait


def qualify(session, *, resume=False):
    status_path = session / 'status.json'
    folder = session / 'input'
    def state():
        status = json.loads(status_path.read_text())
        if status['state'] != 'running':
            raise RuntimeError(f'Playtest exited. See {session / "game.log"}')
        return json.loads((folder / 'input-os.json').read_text())

    def observe(predicate, timeout=15):
        def check():
            value = state()
            return value if predicate(value) else None
        return wait(check, timeout)

    def knight(s):
        return s.get('sidekick_knight') or {}

    ready = observe(lambda s: s['connected'] and s.get('loading', {}).get('phase') == 'Playing'
                    and knight(s).get('base_clip') in (('Idle', 'SwordIdle') if resume else ('Idle',))
                    and s.get('autoattack') is not None and s.get('correction') is not None, 100)
    launcher = json.loads(status_path.read_text())['launcher_pid']
    client = Path(f'/proc/{ready["pid"]}')
    assert client.joinpath('exe').resolve() == session / 'binaries/theia-client'
    assert f'PPid:\t{launcher}\n' in client.joinpath('status').read_text()
    window = wait(lambda: owned_window(ready['pid']))
    desktop = Desktop(os.environ.get("DISPLAY", ":0"))
    desktop.focus(window)
    scale = ready['window'][2]

    def click(point, button=1):
        desktop.click(window, point, scale, button)

    def hold(key, predicate, timeout=2):
        desktop.key_state(key, True)
        try:
            return observe(predicate, timeout)
        finally:
            desktop.key_state(key, False)

    def capture(name):
        screenshot = folder / 'input-os.png'
        screenshot.unlink(missing_ok=True)
        (folder / 'capture.request').write_text(name + '\n')
        wait(lambda: capture_ready(screenshot))
        screenshot.rename(folder / (name + '.png'))

    def feet(s):
        return s['correction']['authority_feet']

    def distance(s):
        return math.hypot(*(s['enemy_global'][i] - feet(s)[i] for i in (0, 2)))

    def angle(value):
        return math.atan2(math.sin(value), math.cos(value))

    def face_enemy():
        for _ in range(8):
            s = observe(lambda s: s.get('enemy_global') and s['classic_facing'] is not None)
            x, _, z = [b-a for a, b in zip(feet(s), s['enemy_global'])]
            goal = math.atan2(-x, -z)
            if abs(angle(goal - s['classic_facing'] * math.tau / 65536)) < .065:
                return
            w, h, _ = s['window']
            desktop.move(window, [w*.57, h*.46], scale)
            desktop.button(3, True)
            try:
                camera_yaw = state()['camera_angles'][0]
                amount = round(max(-400, min(400, -angle(goal-camera_yaw)/.004)))
                desktop.look(amount, 0)
            finally:
                desktop.button(3, False)
            time.sleep(.22)
        raise AssertionError('Could not face the hostile using normal input')

    def equip(item):
        if state()['main_hand_item'] != 'theia.dev.training-' + item:
            if not state()['inventory_open']:
                desktop.key('i')
            position = observe(lambda s: s['inventory_open'] and s[item + '_slot_screen'])
            click(position[item + '_slot_screen'], 3)
            actions = observe(lambda s: s.get('inventory_context', {}).get('actions', {}).get('Equip'))
            click(actions['inventory_context']['actions']['Equip'])
            observe(lambda s: s['main_hand_item'] == 'theia.dev.training-' + item)
            desktop.key('Escape')
            observe(lambda s: not s['inventory_open'])
        return observe(lambda s: knight(s).get('sword_equipped') is (item == 'sword'))

    try:
        desktop.move(window, [ready['window'][0]*.52, ready['window'][1]*.41], scale)
        assert knight(ready)['parts'] == 34
        if resume and state()['inventory_open']:
            desktop.key('Escape')
            observe(lambda s: not s['inventory_open'])
        if not resume:
            assert not knight(ready)['sword_equipped']
        capture('knight-in-game')
        equipped = equip('sword')
        observe(lambda s: knight(s).get('base_clip') == 'SwordIdle')
        start = feet(equipped)
        running = hold('w', lambda s: knight(s).get('base_clip') == 'Run'
                       and math.dist(start, feet(s)) > .5)
        run_stop = observe(lambda s: knight(s).get('base_clip') == 'SwordIdle')
        strafe = hold('q', lambda s: knight(s).get('base_clip') == 'RunLeft'
                      and math.dist(feet(run_stop), feet(s)) > .25)
        observe(lambda s: knight(s).get('base_clip') == 'SwordIdle')
        desktop.key('KP_Divide')
        walk = hold('w', lambda s: knight(s).get('base_clip') == 'Walk')
        desktop.key('KP_Divide')
        observe(lambda s: knight(s).get('base_clip') == 'SwordIdle')
        desktop.key('space')
        jump = observe(lambda s: knight(s).get('base_clip') == 'Jump', 4)
        observe(lambda s: knight(s).get('base_clip') == 'SwordIdle')
        assert knight(strafe)['sword_equipped'] and knight(strafe)['mount_error_metres'] < .0001
        assert .06 < knight(strafe)['wrist_to_socket_metres'] < .13
        wand = equip('wand')
        equipped_again = equip('sword')
        assert not knight(wand)['sword_equipped'] and knight(equipped_again)['sword_equipped']
        print('Knight movement, jump and equipment passed', flush=True)

        for _ in range(40):
            face_enemy()
            d = distance(state())
            if d < 2.35:
                break
            desktop.key_state('w', True)
            try:
                time.sleep(min(.35, max(.035, (d - 2.05)/5)))
            finally:
                desktop.key_state('w', False)
            time.sleep(.22)
        else:
            raise AssertionError('Cannot reach the hostile through normal movement')

        if state()['selected_hostile'] is None:
            desktop.key('Tab')
        selected = observe(lambda s: s['selected_hostile'] is not None, 5)
        swings = selected['autoattack']['swings']
        for dx,dy in [(20,-25),(-20,-25),(0,-30),(0,0),(35,0),(-35,0)]:
            point = observe(lambda s: s['enemy_screen'])['enemy_screen']
            click([point[0]+dx,point[1]+dy], 3)
            time.sleep(.17)
            if state()['autoattack']['phase'] != 'Idle':
                break
        strike = observe(lambda s: s['autoattack']['swings'] > swings
                         and knight(s).get('attack_sequence') is not None
                         and s['attack_animation']['local_starts'] > selected['attack_animation']['local_starts'], 15)
        assert knight(strike)['sword_equipped'] and knight(strike)['mount_error_metres'] < .0001
        assert .06 < knight(strike)['wrist_to_socket_metres'] < .13
        capture('knight-live-swing')
        resolved = observe(lambda s: s['combat']['melee_damage'] > selected['combat']['melee_damage']
                           or s['combat'].get('ordinary_events', 0) > selected['combat'].get('ordinary_events',0))
        desktop.key('BackSpace')
        observe(lambda s: s['autoattack']['phase'] == 'Idle' and knight(s).get('attack_sequence') is None)
        report = {
            'passed': True, 'gpu': ready['adapter'], 'parts': knight(ready)['parts'],
            'movement': {n: {'pose': knight(s), 'authoritative_feet': feet(s)}
                         for n,s in [('run',running),('strafe',strafe),('walk',walk),('jump',jump)]},
            'weapon_swap': True, 'strike': knight(strike), 'attack': strike['attack_animation'],
            'server_swing': strike['autoattack'], 'server_combat': resolved['combat'],
        }
        (folder/'knight-game-qualification.json').write_text(json.dumps(report,indent=2)+'\n')
        print('Knight server-authoritative swing passed. Game stays open for manual play.',flush=True)
    finally:
        desktop.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('session', type=Path)
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    qualify(args.session.resolve(), resume=args.resume)
