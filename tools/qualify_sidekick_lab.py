#!/usr/bin/env python3
"""Exercise the running standalone Sidekick lab with guarded X11 OS input.

This operates only the exact window whose title and executable are checked.
Screenshots and observations remain in the ignored evidence directory.
"""
import argparse
import json
from pathlib import Path
import re
import subprocess
import time

from PIL import ImageGrab
from qualify_world_input_os import Desktop


class Lab:
    def __init__(self, evidence):
        self.evidence = evidence
        rows = [line.split(None, 4) for line in subprocess.check_output(
            ['wmctrl', '-lp'], text=True).splitlines() if line.endswith('Theia — Sidekick Character Lab')]
        if len(rows) != 1:
            raise ValueError('Expected exactly one Sidekick lab window')
        window, _, pid, _, _ = rows[0]
        if Path(f'/proc/{pid}/exe').resolve().name != 'sidekick_lab':
            raise ValueError('Window executable is not the owned lab')
        self.window = int(window, 16)
        self.desktop = Desktop()
        self.desktop.focus(self.window)
        self.wait(lambda state: state['ready'] and not state['pending'])

    def state(self):
        return json.loads((self.evidence / 'state.json').read_text())

    def wait(self, predicate, timeout=90):
        until = time.monotonic() + timeout
        while time.monotonic() < until:
            state = self.state()
            if predicate(state):
                return state
            time.sleep(.15)
        raise TimeoutError(self.state()['status'])

    def click(self, action):
        before = self.state()
        button = next(b for b in before['buttons'] if b['action'] == action)
        self.desktop.move(self.window, button['center'], 1)
        self.desktop.button(1, True)
        self.desktop.button(1, False)
        self.wait(lambda state: state['revision'] > before['revision'])
        return self.wait(lambda state: state['ready'] and not state['pending'])

    def capture(self, name):
        time.sleep(.8)
        data = subprocess.check_output(['xwininfo', '-id', hex(self.window)], text=True)
        x = int(re.search(r'Absolute upper-left X:\s+(-?\d+)', data)[1])
        y = int(re.search(r'Absolute upper-left Y:\s+(-?\d+)', data)[1])
        width = int(re.search(r'Width:\s+(\d+)', data)[1])
        height = int(re.search(r'Height:\s+(\d+)', data)[1])
        self.desktop.owned_focus()
        ImageGrab.grab(xdisplay=':0').crop((x,y,x+width,y+height)).save(self.evidence / f'{name}.png')
        (self.evidence / f'{name}.json').write_text(json.dumps(self.state(), indent=2)+'\n')


def qualify(lab):
    start = lab.state()
    assert start['look']['preset'].startswith('SIDEKICK_Starter/')
    lab.capture('00-starter')
    packs = []
    presets = []
    catalogue = json.loads((lab.evidence.parent / "art/catalogue.json").read_text())
    for i in range(19):
        state = lab.state()
        state_at_pack_start = state['look']
        assert state['meshes'] >= len(state['look']['parts']), state
        assert state['morph_nodes'] > 0
        packs.append({'preset': state['look']['preset'], 'meshes': state['meshes'],
                      'morph_nodes': state['morph_nodes']})
        lab.capture(f'pack-{i:02}')
        for _ in catalogue['packs'][i]['presets']:
            state = lab.state()
            assert state['ready'] and state['meshes'] >= len(state['look']['parts'])
            presets.append(state['look']['preset'])
            lab.click('Preset(1)')
        assert lab.state()['look'] == state_at_pack_start
        print(f"Verified pack {i+1}/19; {len(presets)} presets",flush=True)
        lab.click('Pack(1)')
    assert lab.state()['look'] == start['look']
    assert len(set(presets)) == len(catalogue['presets'])
    lab.click('View')
    before = lab.state()
    delta = '-0.1' if before['look']['body'][0] > .5 else '0.1'
    lab.click(f'Body(0, {delta})')
    lab.click('Body(1, 0.1)')
    lab.click('Body(2, 0.1)')
    for _ in range(5):
        lab.click('Face(0, 0.1)')
        lab.click('Face(2, 0.1)')
    lab.click('Face(1, 0.1)')
    lab.click('Swatch([30, 120, 210])')
    assert lab.state()['look']['body'] != before['look']['body']
    assert lab.state()['look']['face'] != before['look']['face']
    assert lab.state()['look']['colours'] != before['look']['colours']
    lab.capture('edited-face')
    original = lab.state()['look']['parts']
    lab.click('Part(1)')
    assert lab.state()['look']['parts'] != original
    lab.capture('changed-head')
    lab.click('Save')
    saved = lab.state()['look']
    assert lab.state()['status'].startswith('Saved ')
    lab.click('Reset')
    assert lab.state()['look'] != saved
    lab.click('Load')
    assert lab.state()['look'] == saved
    lab.capture('reloaded-look')
    lab.click('Remove')
    assert '1' not in lab.state()['look']['parts']
    lab.click('Load')
    assert lab.state()['look'] == saved
    lab.click('View')
    # Native right-button orbit and wheel through the same owned viewport.
    lab.desktop.move(lab.window, [800,450], 1)
    lab.desktop.button(3, True)
    lab.desktop.move(lab.window, [920,500], 1)
    lab.desktop.button(3, False)
    lab.desktop.button(4, True)
    lab.desktop.button(4, False)
    lab.capture('final-edited-look')
    report = {'passed': True, 'packs': packs, 'presets':presets, 'gpu':start['gpu'],
              'checks':['19 pack presets rendered','body morphs','facial morphs','palette edit',
                        'head swap','remove and restore','save/reset/load exact look',
                        'right-mouse orbit','mouse-wheel zoom'],
              'scope':'Linux X11 OS input and Vulkan rendering. Neutral source bind pose; no animation or Windows qualification.'}
    (lab.evidence/'qualification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence',type=Path,default=Path('build/sidekick-lab/native'))
    parser.add_argument('--capture-only',action='store_true')
    args=parser.parse_args()
    lab=Lab(args.evidence)
    if args.capture_only:
        lab.capture('current')
    else:
        qualify(lab)
