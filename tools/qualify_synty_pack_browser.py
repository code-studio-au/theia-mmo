#!/usr/bin/env python3
"""Exercise the Ancient Empire pack in an owned X11 editor window."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import signal
import subprocess

from gpu_validation import check_gpu_diagnostics
from launch_environment import client_environment
from qualify_world_input_os import Desktop, capture_ready, owned_window, wait


@contextmanager
def editor(binary, options, folder, env):
    report = folder / 'editor.json'
    with (folder / 'editor.log').open('w') as log:
        process = subprocess.Popen([binary, *options, '--report', report], env=env, stdout=log, stderr=log)
        desktop = None
        try:
            window = wait(lambda: owned_window(process.pid), 45)
            desktop = Desktop(env.get('DISPLAY', ':0'))
            desktop.focus(window)

            def state():
                assert process.poll() is None, 'Owned editor exited'
                return json.loads(report.read_text())

            def click(point):
                desktop.move(window, point, 1)
                moved = state()['input_elapsed']
                wait(lambda: state()['input_elapsed'] > moved)
                desktop.button(1, True)
                desktop.button(1, False)
                released = state()['input_elapsed']
                wait(lambda: state()['input_elapsed'] > released)

            wait(lambda: report.exists() and state().get('pack_browser'), 45)
            yield state, click, desktop.key, report
        finally:
            if desktop:
                desktop.close()
            if process.poll() is None:
                process.send_signal(signal.SIGINT)
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


def run(args):
    out = args.output.resolve()
    out.mkdir(parents=True)
    binary = args.binary.resolve()
    cache = out / 'pack-cache'
    env = client_environment(dict(os.environ, WGPU_BACKEND='vulkan',
                                  VK_INSTANCE_LAYERS='VK_LAYER_KHRONOS_validation',
                                  THEIA_PARTICLE_EDITOR_DATA_DIR=str(out / 'particle-data')))
    options = ['--asset-packs', args.sources.resolve(), '--pack-cache', cache,
               '--save-path', out / 'draft.zone.json']

    def packs_ready(state):
        return not state()['pack_browser']['busy']

    def exercise(folder, reopen):
        folder.mkdir()
        with editor(binary, options, folder, env) as (state, click, key, report):
            def pack():
                return state()['pack_browser']

            def type_text(text):
                for letter in text:
                    key('space' if letter == ' ' else letter)
                key('Return')

            def pack_control(action=None, label=None, prefix=None, enabled=False):
                return wait(lambda: next((item for item in pack()['controls']
                                          if (action is None or item['action'] == action)
                                          and (prefix is None or item['action'].startswith(prefix))
                                          and (label is None or item['label'] == label)
                                          and (not enabled or not item['disabled'])), None))

            def pack_click(action=None, label=None, prefix=None):
                pack_control(action, label, prefix, enabled=True)
                # Use bounds from a settled layout after replacing the filtered grid.
                previous = state()['input_elapsed']
                wait(lambda: state()['input_elapsed'] > previous)
                click(pack_control(action, label, prefix, enabled=True)['centre'])

            def model_click(target):
                control = wait(lambda: next((item for item in state()['workspace_controls']
                                             if item['target'] == target and not item['menu_item']
                                             and min(item['size']) > 0), None))
                click(control['centre'])

            def search_field(is_pack, text):
                field = wait(lambda: next((field for field in pack()['search']
                                           if field['pack'] == is_pack), None))
                click(field['centre'])
                type_text(text)
                wait(lambda: any(field['pack'] == is_pack and field['value'] == text
                                 for field in pack()['search']))

            model_click('AssetBrowser')
            pack_click('Show(true)')
            wait(lambda: pack()['open'] and packs_ready(state))
            search_field(True, 'ancient empire')
            pack_click(label='Ancient Empire Pack')
            wait(lambda: pack()['indexed'] > 600 and packs_ready(state), 45)
            count = pack()['indexed']
            wait(lambda: pack()['source_thumbnails'] > 0, 45)
            box = 'CheckItem('
            plinth, other = 'Prop Plinth 01', 'Prop Plinth 02'
            if reopen:
                assert pack()['marked'] == 0, pack()
                search_field(False, 'prop plinth')
                wait(lambda: pack_control(label=plinth, prefix=box)['excluded'])
                assert not pack_control(label=other, prefix=box)['checked']
                pack_click(label=plinth, prefix=box)
                wait(lambda: not pack_control(label=plinth, prefix=box)['excluded'])
                assert not pack_control(label=plinth, prefix=box)['checked']
                pack_click(label=plinth, prefix=box)
                wait(lambda: pack()['marked'] == 1)
                pack_click('ImportSelected')
                wait(lambda: packs_ready(state) and '1 imported' in pack()['status'], 90)
            else:
                assert not (cache / 'converted').exists(), 'Browsing converted a source model'
                assert pack_control('SelectAll')['disabled'] and pack_control('ClearAll')['disabled']
                pack_click(label='Props')
                scrollbar = wait(lambda: pack()['scrollbar'])
                assert not any(c['action'] in ('Previous', 'Next') for c in pack()['controls'])
                x, y = scrollbar['centre']
                click((x, y + scrollbar['height'] * .35))
                wait(lambda: pack()['scrollbar'] and pack()['scrollbar']['position'] > 0)
                search_field(False, 'roof topper 01')
                pack_click('Category(0)')
                pack_click(label='Bld Roof Topper 01', prefix=box)
                wait(lambda: pack()['marked'] == 1)
                pack_click(label='Props')
                search_field(False, 'prop plinth')
                pack_click('SelectAll')
                wait(lambda: 100 < pack()['marked'] < count)
                checked = pack()['marked']
                wait(lambda: pack_control(label=other, prefix=box)['checked'])
                pack_click(label=other, prefix=box)
                wait(lambda: pack()['marked'] == checked - 1)
                assert pack_control(label=other, prefix=box)['excluded']
                assert pack()['selected'] is None, 'Checkbox also selected the asset for preview'
                pack_click('ClearAll')
                wait(lambda: pack()['marked'] == 1)
                assert pack_control(label=other, prefix=box)['excluded']
                pack_click(label='Buildings')
                pack_click('ClearAll')
                wait(lambda: pack()['marked'] == 0)
                pack_click(label='Props')
                pack_click(label=plinth, prefix=box)
                wait(lambda: pack()['marked'] == 1)
                pack_click(label=plinth, prefix='Item(')
                wait(lambda: pack()['selected'])
                guid = pack()['selected']
                pack_click('Preview')
                wait(lambda: state()['asset_preview']['active'] and packs_ready(state), 90)
                preview_path, = (cache / 'converted').glob(f'*/{guid}/catalog.json')
                time_before = preview_path.stat().st_mtime_ns
                assert not (cache / 'approved').exists(), 'Preview admitted a model for placement'
                assert pack_control(label=plinth, prefix=box)['checked']
                key('F12')
                wait(lambda: capture_ready(report.with_suffix('.png')), 45)
                pack_click('ImportSelected')
                wait(lambda: packs_ready(state) and '1 imported' in pack()['status'], 90)
                assert preview_path.stat().st_mtime_ns == time_before
                assert (cache / 'approved' / f'{guid}.json').is_file()
                assert len(list((cache / 'approved').glob('*.json'))) == 1

            pack_click('Show(false)')
            wait(lambda: not pack()['open'])
            click(state()['asset_search']['centre'])
            type_text('prop plinth 01')
            wait(lambda: state()['asset_search']['value'] == 'prop plinth 01')
            card = wait(lambda: next((item for item in state()['workspace_controls']
                                       if item['target'].startswith('AssetSelect(')
                                       and min(item['size']) > 0), None))
            before = len(state()['document'].get('scenery', []))
            click(card['centre'])
            wait(lambda: state()['asset_preview']['active'] and state()['asset_preview']['selected'] is not None, 45)
            model_click('AssetPlace')
            wait(lambda: len(state()['document'].get('scenery', [])) == before + 1)
            model = state()['document']['scenery'][-1]
            assert model['asset'].startswith('synty.pack.'), model
            assert not (out / 'draft.zone.json').exists()
            if not reopen:
                pack_click('Show(true)')
                pack_click(label=plinth, prefix=box)
                wait(lambda: pack_control(label=plinth, prefix=box)['excluded'])
                assert 'removed from Models' in pack()['status']
                pack_click('Show(false)')
                wait(lambda: not any(c['target'].startswith('AssetSelect(') and min(c['size']) > 0
                                    for c in state()['workspace_controls']))
                assert len(state()['document']['scenery']) == before + 1
                assert state()['document']['scenery'][-1] == model
            return count, state()['gpu'], model['asset']

    count, gpu, asset = exercise(out / 'fresh', False)
    _, restored_gpu, restored_asset = exercise(out / 'reopen', True)
    assert (gpu, asset) == (restored_gpu, restored_asset)
    headless = subprocess.check_output([binary, '--check-scenery', '--pack-cache', cache], env=env, text=True)
    checked = json.loads(headless.splitlines()[-1])
    assert checked['loaded'] and [item['id'] for item in checked['assets']] == [asset]
    diagnostics = [check_gpu_diagnostics((out / name / 'editor.log').read_text(), allow_surface_resize=True)
                   for name in ('fresh', 'reopen')]
    result = dict(passed=True, prefab_candidates=count, asset=asset, gpu=gpu,
                  selection_restore=True, category_bulk_checks=True, continuous_scroll=True,
                  exclusion_and_reapproval=True, preview_cache_reused=True, admitted_and_placed=True,
                  gpu_diagnostics=diagnostics)
    (out / 'qualification.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources', type=Path, default=Path.home() / 'Downloads/Synty Models')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--binary', type=Path, default=Path('target/release/theia-zone-editor'))
    run(parser.parse_args())
