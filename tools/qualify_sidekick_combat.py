#!/usr/bin/env python3
"""Drive the Knight demo through the lab's X11 buttons and capture evidence."""
import argparse
import json
import math
from pathlib import Path

from qualify_sidekick_lab import Lab


def verify_grip(state):
    animation = state['animation']
    assert animation['sword_visible'] and animation['sword_on_socket'], animation
    assert math.dist(animation['sword'], animation['socket']) < .0001, animation
    assert .06 < math.dist(animation['wrist'], animation['socket']) < .13, animation


def qualify(lab):
    initial = lab.state()
    assert not initial['animation']['active'], 'Start with a fresh lab window'
    lab.click('CombatMode')
    state = lab.wait(lambda s: s['animation']['clip'] == 'Idle' and bool(s['animation']['wrist']))
    assert state['ready'] and state['meshes'] == 34 and state['look']['preset'].endswith('/FantasyKnights_01')
    assert not state['animation']['sword_visible']
    lab.capture('knight-idle')
    lab.click('Animation(Move(Walk))')
    assert lab.state()['animation']['clip'] == 'Walk'
    lab.capture('knight-walk')
    lab.click('Animation(Combo)')
    enter = lab.wait(lambda s: s['animation']['clip'] == 'Enter')
    assert not enter['animation']['sword_visible']
    lab.wait(lambda s: s['animation']['clip'] == 'Combo A')
    lab.click('Animation(Pause)')
    swing = lab.state()
    assert swing['animation']['paused']
    verify_grip(swing)
    lab.capture('knight-swing')
    lab.click('Animation(Step)')
    stepped = lab.state()
    assert stepped['animation']['paused'] and stepped['animation']['clip'] == swing['animation']['clip']
    assert .0001 < stepped['animation']['seconds'] - swing['animation']['seconds'] <= 1/30 + .001
    verify_grip(stepped)
    assert math.dist(stepped['animation']['wrist'], swing['animation']['wrist']) > .001
    lab.click('Animation(Pause)')
    ready = lab.wait(lambda s: s['animation']['completed'] == 1)
    assert ready['animation']['visited'] == ['Idle', 'Walk', 'Enter', 'Combo A', 'Combo B', 'Combo C', 'Recover', 'Ready']
    verify_grip(ready)
    lab.capture('knight-sword-ready')
    lab.click('Animation(Move(Run))')
    exiting = lab.wait(lambda s: s['animation']['clip'] == 'Exit')
    assert not exiting['animation']['sword_visible']
    run = lab.wait(lambda s: s['animation']['clip'] == 'Run' and not s['animation']['sword_visible'])
    assert run['animation']['visited'][-3:] == ['Ready', 'Exit', 'Run']
    lab.capture('knight-run')
    lab.click('CombatMode')
    editor = lab.state()
    assert not editor['animation']['active'] and editor['look'] == initial['look']
    assert editor['meshes'] >= len(editor['look']['parts'])
    report = {
        'passed': True, 'gpu': ready['gpu'], 'sequence': run['animation']['visited'],
        'knight_parts': state['meshes'], 'editor_look_restored': True,
        'frame_step_seconds': stepped['animation']['seconds']-swing['animation']['seconds'],
        'swing_grip': swing['animation'], 'ready_grip': ready['animation'],
        'scope': 'X11 mouse input and Bevy Vulkan playback of FantasyKnights_01 on the lab stage.',
    }
    (lab.evidence / 'combat-qualification.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))
    lab.click('CombatMode')
    lab.wait(lambda s: s['animation']['clip'] == 'Idle')
    lab.click('Animation(Combo)')
    lab.wait(lambda s: s['animation']['completed'] == 1)
    lab.capture('ready-to-use')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, default=Path('build/sidekick-lab/combat-native'))
    qualify(Lab(parser.parse_args().evidence))
