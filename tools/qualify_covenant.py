#!/usr/bin/env python3
"""Linux authenticated world entry, map and optional in-world quest through isolated Xvfb.

Example from the repository root
    python3 tools/qualify_covenant.py PACKAGE MAP --checkpoint 5892 4882 \
        --accept theia.covenant.flour-mark --ask theia.covenant.lysa.water

All account and character changes belong to temporary local services. A checkpoint
sets only the initial body centre before admission. Further input goes through the
game window on the new display. The default software Vulkan adapter makes this
a functional check, unsuitable for measuring native GPU performance.
"""

import argparse
from contextlib import ExitStack
import json
import math
import os
from pathlib import Path
import re
import secrets
import select
import shutil
import subprocess
import sys
import tempfile
import time

from edit_local import environment
from launch_environment import client_environment
from play_local import stop_launcher
from prepare_covenant_settlements import surface_sampler
from private_identity import Identity
from private_postgres import Cluster
from qualify_world_input_os import Desktop, capture_ready, wait

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / 'build'


def isolated_display(stack, scratch, out, executable, resolution='1280x800'):
    auth = scratch / 'Xauthority'
    auth.touch(mode=0o600)
    cookie = secrets.token_hex(16)

    def allow(display):
        subprocess.run(['xauth', '-f', str(auth)], input=f'add {display} . {cookie}\n',
                       text=True, check=True, stdout=subprocess.DEVNULL)

    allow(':9999')
    read, write = os.pipe()
    try:
        xvfb = subprocess.Popen(
            [executable, '-displayfd', str(write), '-screen', '0', resolution+'x24',
             '-nolisten', 'tcp', '-noreset', '-auth', str(auth)],
            pass_fds=(write,), start_new_session=True, stderr=subprocess.STDOUT,
            stdout=stack.enter_context((out / 'x11.log').open('w')))
        stack.callback(stop_launcher, xvfb)
        os.close(write)
        write = None
        if not select.select([read], [], [], 15)[0]:
            raise RuntimeError('Virtual display did not start')
        display = ':' + os.read(read, 32).decode('ascii').strip()
    finally:
        os.close(read)
        if write is not None:
            os.close(write)
    if not display[1:].isdecimal() or display == os.getenv('DISPLAY') or xvfb.poll() is not None:
        raise RuntimeError('Expected a private Xvfb display')
    allow(display)
    for key, value in [('DISPLAY', display), ('XAUTHORITY', str(auth))]:
        if key in os.environ:
            stack.callback(os.environ.__setitem__, key, os.environ[key])
        else:
            stack.callback(os.environ.pop, key, None)
        os.environ[key] = value
    return display


def game_window(pid):
    # A bare Xvfb display has no window manager to query via wmctrl.
    lines = subprocess.check_output(['xwininfo', '-root', '-tree'], text=True)
    for xid in re.findall(r'(0x[0-9a-f]+) "[^"]*Theia[^"]*"', lines):
        owner = subprocess.check_output(['xprop', '-id', xid, '_NET_WM_PID'], text=True)
        if owner.rsplit('=', 1)[-1].strip() == str(pid):
            geometry = subprocess.check_output(['xwininfo', '-id', xid], text=True)
            if 'Map State: IsViewable' in geometry:
                return int(xid, 16)


def set_checkpoint(cluster, package, x, z):
    zone = json.loads((package / 'zone.json').read_text())
    terrain = Path(zone['imported_terrain']['package'])
    # Stored body centre includes half the 1.8 m capsule plus controller skin.
    y = float(surface_sampler(terrain)(x, z)) + .908
    if not all(map(math.isfinite, (x, y, z))):
        raise ValueError('Invalid checkpoint')
    changed = cluster.query(f"""
        UPDATE theia.characters AS c SET x={x}, y={y}, z={z}
        FROM theia.character_names AS n WHERE n.character_id=c.character_id
        AND n.realm_id=c.realm_id AND n.display_name='Stonewatch' RETURNING 1;
    """)
    if changed.returncode != 0 or changed.stdout.splitlines().count('1') != 1:
        raise RuntimeError('Failed to set isolated synthetic position')


def enter_world(desktop, menu, state, identity, cluster, args):
    def click(label):
        x, y, w, h = wait(lambda: menu()['widgets'].get(label), 20)
        desktop.click(desktop.window, [x + w / 2, y + h / 2], 1, 1)
        time.sleep(.4)

    def type_field(label, value):
        click(label)
        for char in value:
            if char.isupper():
                desktop.key_state('Shift_L', True)
            try:
                desktop.key('minus' if char == '-' else char.lower())
            finally:
                if char.isupper():
                    desktop.key_state('Shift_L', False)
            time.sleep(.14)

    wait(lambda: menu()['page'] == 'Login' and menu()['widgets'].get('Username'), 45)
    wait(lambda: state()['cursor']['focused'])
    type_field('Username', identity.username)
    type_field('Account(Password)', identity.password)
    click('Login')
    wait(lambda: menu()['page'] == 'Characters', 70)
    click('New')
    wait(lambda: menu()['page'] == 'Create' and menu()['preview_ready'], 65)
    type_field('Name', 'Stonewatch')
    click('Create')
    wait(lambda: menu()['page'] == 'Characters' and menu()['character_count'] == 1, 60)
    if args.race:
        # Exercise the normal saved-character admission path in the isolated
        # fixture. Change only the fresh, disposable character before entry.
        from play_covenant import wayfarer
        look = wayfarer(args.race)
        encoded = bytes([255, look['race'], look['female'], *look['parts'], *look['colours']])
        changed = cluster.query(f"""
            UPDATE theia.characters AS c SET appearance=decode('{encoded.hex()}', 'hex')
            FROM theia.character_names AS n WHERE n.character_id=c.character_id
            AND n.realm_id=c.realm_id AND n.display_name='Stonewatch' RETURNING 1;
        """)
        if changed.returncode != 0 or changed.stdout.splitlines().count('1') != 1:
            raise RuntimeError('Failed to set isolated race')
    if args.checkpoint:
        set_checkpoint(cluster, args.package, *args.checkpoint)
    click('Enter')

    def loaded():
        sample = state()
        loading = sample['loading']
        if loading['phase'] == 'Failed':
            raise RuntimeError(loading['failure'])
        return (loading['phase'] == 'Playing' and sample['connected']
                and all(loading['entered_with'].values()) and sample['rendered_body'])

    position = wait(loaded, 210)
    if args.checkpoint and math.dist(position[::2], args.checkpoint) > 1.5:
        raise RuntimeError('Connected player did not restore at the requested checkpoint')


def press_widget(desktop, state, point, button=1, pressed=None):
    # Give the software renderer time to paint hover and see mouse-down.
    desktop.move(desktop.window, point, state()['window'][2])
    wait(lambda: math.dist(state()['cursor']['position'] or [-100,-100], point) < 2., 15)
    time.sleep(.35)
    desktop.button(button, True)
    try:
        if pressed is None:
            time.sleep(.75)
        else:
            wait(pressed, 15)
    finally:
        desktop.button(button, False)


def walk_to_opening_contact(desktop, state, npc):
    """Follow the open market lanes using the initial north-facing camera."""
    goal = next(c['global'] for c in state()['contacts'] if c['npc'] == npc)
    x, _, z = goal
    waypoints = {
        'theia.people.darian': [(0, x)],
        'theia.people.anwen': [(0, x), (2, z)],
        # The direct eastward line can clip the prop and tree six metres
        # west of Brenna. Cross the open lane to her south before turning in.
        'theia.covenant.brenna': [(2, z + 5), (0, x), (2, z)],
        'theia.people.elara': [(2, z), (0, x)],
    }[npc]
    for axis, target in waypoints:
        # Software rendering can deliver a few extra steps after key-up.
        # Re-read the rendered position before making small corrections.
        for _ in range(4):
            delta = target - state()['rendered_body'][axis]
            if abs(delta) <= 1.8:
                break
            sign = 1 if delta > 0 else -1
            negative, positive = ('q', 'e') if axis == 0 else ('w', 's')
            key = positive if delta > 0 else negative
            desktop.key_state(key, True)
            try:
                wait(lambda: sign * (target - state()['rendered_body'][axis])
                     <= min(1.9, abs(delta) / 2), 90)
            except TimeoutError as exc:
                raise RuntimeError(f'Walk to {npc} stalled at {state()["rendered_body"]} '
                                   f'while holding {key} towards {target}') from exc
            finally:
                desktop.key_state(key, False)
            time.sleep(1.5)
    sample = state()
    actor = next(c for c in sample['contacts'] if c['npc'] == npc)
    if (math.dist(sample['rendered_body'], goal) > 3 or not actor['rendered_global']
            or math.dist(actor['rendered_global'], goal) > .1 or not actor['screen']
            or not all(0 <= v < size for v, size in zip(actor['screen'], sample['window']))):
        raise RuntimeError(f'{npc} outside the viewport or conversation range after walk')
    # A projected point can be behind scenery. Retain the approach for visual
    # inspection alongside the capture, without certifying pixel visibility.
    return dict(npc=npc, player=sample['rendered_body'], screen=actor['screen'])


def accept_quest(desktop, state, args, capture):
    rows = json.loads((args.package / 'world/gameplay/quest.json').read_text())['quests']
    quest = next(row for row in rows if row['id'] == args.accept)

    def journal():
        return state()['quest_journal']

    def progress():
        return next((q for q in journal()['quests'] if q['id'] == args.accept), None)

    def widget(kind, key, value):
        return next((w['point'] for w in journal()[kind] if w[key] == value), None)

    def close_dialogue():
        if state()['dialogue_open']:
            desktop.hold_key('Escape', .35)
            wait(lambda: not state()['dialogue_open'])

    def quest_button(quest_id, name):
        point = wait(lambda: state()['dialogue_open'] and widget('buttons', 'quest', quest_id))
        capture(name)
        press_widget(desktop, state, point, pressed=lambda: any(
            w['quest'] == quest_id and w['pressed'] for w in journal()['buttons']))

    player = state()['rendered_body']
    nearest = min(state()['contacts'], key=lambda c: math.dist(c['global'], player))
    if nearest['npc'] != quest['giver'] or math.dist(nearest['global'], player) > 3:
        raise ValueError('Place the player within 3 m of the requested giver')
    desktop.hold_key('f', .35)
    quest_button(args.accept, 'offer')
    wait(lambda: progress() and progress()['status'] == 'Active', 35)
    if args.ask:
        objective = next(o for o in quest['stages'][0]['objectives']
                         if o.get('interaction') == args.ask and o['npc'] == quest['giver'])
        choice = wait(lambda: widget('choices', 'choice', args.ask))
        press_widget(desktop, state, choice)
        wait(lambda: progress()['counts'][objective['id']] > 0)
    capture('quest')
    if args.opening:
        approaches = []
        stops = ['patrol']
        if args.opening_handoff:
            second = next(row for row in rows if row['id'] == 'theia.quest.human.launch.0002')
            stops.extend(['anwen', 'brenna', 'elara'])
        stages = quest['stages'] if args.opening_handoff else quest['stages'][:1]
        for name, stage in zip(stops, stages, strict=True):
            close_dialogue()
            objective, = stage['objectives']
            approaches.append(walk_to_opening_contact(desktop, state, objective['npc']))
            desktop.hold_key('f', .35)
            choice = wait(lambda: widget('choices', 'choice', objective['interaction']), 35)
            capture(name)
            if args.opening_handoff and name == 'patrol' and widget('buttons', 'quest', second['id']):
                raise RuntimeError('Darian offered Q002 while Q001 was still active')
            press_widget(desktop, state, choice)
            wait(lambda: progress()['counts'][objective['id']] == 1, 35)
            capture(name + '-reply')
        if not args.opening_handoff:
            return progress()
        close_dialogue()
        desktop.hold_key('f', .35)
        quest_button(quest['id'], 'turn-in')
        wait(lambda: progress()['status'] == 'Completed' and journal()['xp'] == quest['experience'], 35)
        capture('returned')
        close_dialogue()
        approaches.append(walk_to_opening_contact(desktop, state, second['giver']))
        desktop.hold_key('f', .35)
        quest_button(second['id'], 'second-offer')
        wait(lambda: any(q['id'] == second['id'] and q['status'] == 'Active'
                         for q in journal()['quests']), 35)
        capture('second-active')
        return dict(quests=journal()['quests'], xp=journal()['xp'], approaches=approaches)
    return progress()


def inspect_contact(desktop, state, args, capture):
    """Check a fresh character can greet this actor without bypassing quest gates."""
    root = args.package / 'world/gameplay'
    profiles = json.loads((root / 'dialogue.json').read_bytes())['contacts']
    profile, = [c for c in profiles if c['npc'] == args.contact]
    sample = state()
    actor, = [c for c in sample['contacts'] if c['npc'] == args.contact]
    if (not actor['rendered_global'] or math.dist(actor['global'], actor['rendered_global']) > .1
            or math.dist(actor['global'], sample['rendered_body']) > 3 or not actor['screen']
            or not all(0 <= v < size for v, size in zip(actor['screen'], sample['window']))):
        raise RuntimeError(f'{args.contact} missing from view or outside interaction range')
    desktop.hold_key('f', .35)
    wait(lambda: state()['dialogue_ui']['node'] == profile['start'] and state()['dialogue_open'], 35)
    capture('greeting')
    offers = [w['quest'] for w in state()['quest_journal']['buttons']]
    quests = json.loads((root / 'quest.json').read_bytes())['quests']
    locked = {q['id'] for q in quests if q['prerequisites'] or q.get('race_finales')}
    if args.race in ('human','dwarf','korrath','aelari'):
        locked.update(q['id'] for q in quests if q.get('alliance') == 'dominion')
    if locked.intersection(offers):
        raise RuntimeError(f'Premature offers at {args.contact}')
    return dict(npc=args.contact, screen=actor['screen'], node=profile['start'], offers=offers)


def ride_ore_lift(desktop, state, package, capture):
    """Use the actual operator buttons at both ends and verify both rendered landings."""
    world = json.loads((package/'world/authored.world.json').read_bytes())
    feet = {row['npc']: row['feet'] for row in world['contacts']}
    rides = []
    for direction, station in [('up', 'upper'), ('down', 'lower')]:
        choice = 'theia.ashen.lift.' + direction
        destination = 'theia.people.ashen-' + station
        desktop.hold_key('f', .35)
        point = wait(lambda: next((w['point'] for w in state()['quest_journal']['choices']
                                  if w['choice'] == choice), None), 35)
        capture('board-' + direction)
        press_widget(desktop, state, point)

        def arrived():
            view = state()
            player = view['rendered_body']
            if (view['connected'] and player and not view['dialogue_open']
                    and math.dist(player, feet[destination]) < 3
                    and abs(player[0] - feet[destination][0]) > 1
                    and any(c['npc'] == destination and c['rendered_global'] for c in view['contacts'])):
                return player

        position = wait(arrived, 60)
        capture('land-' + direction)
        rides.append(dict(choice=choice, position=position))
    return rides


def inspect_camp(desktop, state, capture):
    """Enter from the south, observe the pickets and select an actual enemy."""
    def members():
        return [row for row in state()['target_entities'] or []
                if 61000 <= (row.get('group') or 0) <= 61004]

    wait(lambda: len(members()) == 11, 30)
    leader, = [row for row in members() if row['boss']]
    if leader['name'] != 'Grinny Two-Sacks' or leader['level'] != 3:
        raise RuntimeError('Unexpected camp leader')
    if state()['main_hand_item'] != 'theia.dev.training-wand':
        desktop.hold_key('i', .32)
        point = wait(lambda: state()['wand_slot_screen'], 25)
        press_widget(desktop, state, point, 3)
        equip = wait(lambda: state()['inventory_context']['actions'].get('Equip'), 25)
        press_widget(desktop, state, equip)
        wait(lambda: state()['main_hand_item'] == 'theia.dev.training-wand', 25)
        desktop.hold_key('Escape', .32)
        wait(lambda: not state()['inventory_open'], 20)
    picket_line = state()['rendered_body'][2] - 14
    desktop.key_state('w', True)
    try:
        wait(lambda: state()['rendered_body'][2] < picket_line, 35)
    finally:
        desktop.key_state('w', False)
    desktop.hold_key('Tab', .35)
    selected = wait(lambda: state()['selected_hostile'], 15)
    target = next(t for t in members() if t['entity'] == selected)
    def health():
        return next(row['current'] for row in state()['combat_targets'] if row['entity'] == selected)

    before = health()
    for _ in range(3):
        desktop.hold_key('1', .35)
        time.sleep(1.8)
        if health() < before:
            break
    after = health()
    capture('encounter')
    snapshot = state()
    if after >= before:
        raise RuntimeError(f"No health change after casting. Last reply {snapshot['ability_reply']}")
    return dict(leader=leader,selected=target,health=[before,after],actors=members(),position=snapshot['rendered_body'],
                visuals=snapshot['creature_visuals'],ability=snapshot['ability_reply'])


def qualify(args):
    os.umask(0o077)
    base = BUILD / 'covenant-realm'
    base.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix='xvfb-', dir=base))
    print(out, flush=True)
    with ExitStack() as stack:
        scratch = Path(stack.enter_context(tempfile.TemporaryDirectory(dir=BUILD)))
        display = isolated_display(stack, scratch, out, args.xvfb)
        fixture = Identity(scratch / 'provider', BUILD / 'identity-sdk', token_seconds=1800,
                           interactive=True)
        fixture.password = 't7' + secrets.token_hex(13)
        fixture.users = [(fixture.username, fixture.password)]
        identity = stack.enter_context(fixture)
        cluster = stack.enter_context(Cluster(scratch / 'cluster', BUILD / 'postgres-sdk',
                                              isolate_process=True))
        env = environment(client_environment(os.environ), identity, cluster, out, 1800)
        env.update(DISPLAY=display, WINIT_UNIX_BACKEND='x11', WGPU_BACKEND='vulkan',
                   VK_DRIVER_FILES=str(args.vulkan_icd.resolve()), BROWSER='/bin/false',
                   THEIA_WORLD_INPUT_OS_QUALIFY=str(out), THEIA_ZONE_MAP_DIRECTORY=str(args.map))
        env.pop('WAYLAND_DISPLAY', None)
        if args.routes_sha256:
            env['THEIA_FIELD_ROUTES_SHA256'] = args.routes_sha256
        command = [sys.executable, 'tools/account_population_playtest.py',
                   '--package', str(args.package), '--players', str(BUILD / 'modular-hero-v2/art'),
                   '--binaries', str(args.binaries.resolve()), '--output', str(out / 'owned'),
                   '--gameplay-manifest', str(args.package / 'world/gameplay/gameplay.manifest.json'),
                   '--window-size', '1280x800', '--fantasy-ui', str(BUILD / 'sidekick-lab/game-hud'),
                   '--ui-preferences', str(out / 'interface.json')]
        launcher = subprocess.Popen(command, env=env, cwd=ROOT, stdin=subprocess.PIPE,
                                    stdout=stack.enter_context((out / 'launcher.log').open('w')),
                                    stderr=subprocess.STDOUT, start_new_session=True)
        stack.callback(stop_launcher, launcher)

        def load(name):
            if launcher.poll() is not None:
                raise RuntimeError('Owned game stopped. Check launcher.log')
            return json.loads((out / name).read_text())

        def state():
            return load('input-os.json')

        def capture(name):
            time.sleep(.8)
            (out / 'capture.request').write_text(name)
            wait(lambda: capture_ready(out / 'input-os.png'), 60)
            (out / 'input-os.png').rename(out / f'{name}.png')

        window = wait(lambda: game_window(state()['pid']), 240)
        desktop = Desktop(display)
        stack.callback(desktop.close)
        desktop.window = window
        desktop.x.XSetInputFocus(desktop.display, window, 2, 0)
        desktop.x.XFlush(desktop.display)
        enter_world(desktop, lambda: load('owned/runtime/frontend-evidence.json'),
                    state, identity, cluster, args)
        time.sleep(5)
        capture('world')
        sample = state()
        result = dict(phase=sample['loading']['phase'], entered=sample['loading']['entered_with'],
                      world_position=sample['rendered_body'], checkpoint=args.checkpoint,
                      adapter=sample['adapter'], package=str(args.package), race=args.race,
                      contacts=[c['npc'] for c in sample['contacts']])
        nearby = {c['npc'] for c in sample['contacts'] if c['npc'].startswith('theia.people.ashen-')
                  and math.dist(c['global'], sample['rendered_body']) < 20}
        if nearby:
            from covenant_wardrobe import WIRE
            world = json.loads((args.package/'world/authored.world.json').read_bytes())
            looks = {c['npc']: c['settings']['appearance'] for c in world['contacts'] if c['npc'] in nearby}
            models = {m['npc']: m for m in sample['npc_models'] if m['ready'] and m['visible']}
            for npc in nearby:
                if npc not in models or models[npc]['appearance'] != looks[npc]:
                    raise RuntimeError(f'{npc} missing its authored model or appearance')
            result['rendered_races'] = {npc: WIRE['races'][look['race']]['id'] for npc, look in looks.items()}
        if args.camp:
            result['camp'] = inspect_camp(desktop, state, capture)
        desktop.key('m')
        capture('map')
        if nearby and args.race:
            chart = json.loads((args.map/'overview.json').read_bytes())
            view = state()['zone_map']
            dominion = args.race in ('orc', 'halfling', 'vaelari', 'vorrath')
            faction = 'dominion' if dominion else 'covenant'
            rows = [i for i, mark in enumerate(chart['landmarks'])
                    if mark.get('alliance', faction) == faction]
            if (view['rows'] != rows or not set(view['pins']) <= set(rows)
                    or any(i not in view['pins'] for i in rows if chart['landmarks'][i]['major'])
                    or view['title'] != ('Ashen Reach' if dominion else chart['title'])):
                raise RuntimeError(f'Wrong expedition map for {args.race}')
            result['map'] = dict(title=view['title'], landmarks=len(rows), pins=len(view['pins']))
        desktop.key('m')
        if args.accept:
            time.sleep(1)
            result['quest'] = accept_quest(desktop, state, args, capture)
        if args.contact:
            time.sleep(1)
            result['greeting'] = inspect_contact(desktop, state, args, capture)
        if args.ore_lift:
            time.sleep(1)
            result['rides'] = ride_ore_lift(desktop, state, args.package, capture)
        if not state()['connected']:
            raise RuntimeError('Client disconnected during qualification')
    (out / 'qualification.json').write_text(json.dumps(result, indent=2) + '\n')
    print(result, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package', type=Path)
    parser.add_argument('map', type=Path)
    parser.add_argument('--race', choices=('human','dwarf','korrath','aelari','orc','halfling','vorrath','vaelari'))
    parser.add_argument('--checkpoint', type=float, nargs=2, metavar=('X', 'Z'))
    parser.add_argument('--camp', action='store_true', help='Walk through Crowsack Yard and target a guard')
    parser.add_argument('--opening', action='store_true', help='Accept Q001 and walk to Darian for the first objective')
    parser.add_argument('--opening-handoff', action='store_true',
                        help='Walk all four Q001 conversations, turn in at Elara and accept Q002 at Darian')
    parser.add_argument('--accept', help='Quest ID offered by a visible giver within 3 m')
    parser.add_argument('--ask', help='First-stage interaction ID on the same contact')
    parser.add_argument('--contact', help='Check one nearby NPC, greeting and locked quest offers')
    parser.add_argument('--ore-lift', action='store_true', help='Ride the Ashen Reach lift up and back')
    parser.add_argument('--routes-sha256', help='Pin the server patrol cache for this exact package')
    parser.add_argument('--binaries', type=Path, default=ROOT / 'target/release')
    parser.add_argument('--xvfb', type=Path, default=shutil.which('Xvfb') or
                        BUILD / 'sprinkles-review/xvfb-root/usr/bin/Xvfb')
    parser.add_argument('--vulkan-icd', type=Path, default=Path('/usr/share/vulkan/icd.d/lvp_icd.json'))
    args = parser.parse_args()
    if args.opening_handoff:
        args.opening = True
    if args.ore_lift:
        if args.checkpoint or args.opening or args.camp or args.accept or args.contact:
            parser.error('--ore-lift supplies its own starting point and both operator interactions')
        from covenant_ashen_reach import LOWER
        args.checkpoint = [LOWER[0] - 1.5, LOWER[1] + 2]
        args.race = args.race or 'orc'
    if args.contact and (args.opening or args.camp or args.accept):
        parser.error('--contact is a separate greeting check')
    if args.opening:
        if args.checkpoint or args.accept or args.ask or args.camp:
            parser.error('--opening supplies the checkpoint and quest')
        args.checkpoint = [1325, 3635]
        args.accept = 'theia.quest.human.launch.0001'
    if args.ask and not args.accept:
        parser.error('--ask requires --accept')
    if args.camp:
        if args.checkpoint or args.accept:
            parser.error('--camp supplies its own starting point')
        args.checkpoint = [1216, 3423]
    args.package, args.map = args.package.resolve(), args.map.resolve()
    for path in (args.package / 'population.json', args.map / 'overview.json', args.xvfb, args.vulkan_icd):
        if not path.is_file():
            parser.error(f'Missing {path}')
    if (args.opening or args.camp) and any((p/'districts.json').is_file()
                                          for p in args.package.parents[:3]):
        from covenant_continent import translated
        args.checkpoint = list(translated(args.checkpoint))
    qualify(args)


if __name__ == '__main__':
    main()
