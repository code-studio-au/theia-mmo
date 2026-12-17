"""Native one-window title/create/roster/world flow with owned OIDC and PostgreSQL."""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time
import urllib.parse
from PIL import Image, ImageChops, ImageStat
from edit_zone import build_environment
from private_identity import Identity
from private_postgres import Cluster
from qualify_world_input_os import Desktop, owned_window, wait, capture_ready
from gpu_validation import check_gpu_diagnostics


def sidekick_combat_check(desktop, window, state, screenshot, folder):
    scale = state()['window'][2]

    def avatar():
        return next(v for v in state()['sidekick_players'] if v['local'])

    def click(point, button=1):
        desktop.click(window, point, scale, button)

    if state()['main_hand_item'] != 'theia.dev.training-sword':
        desktop.key('i')
        click(wait(lambda: state()['sword_slot_screen'], 15), 3)
        click(wait(lambda: state()['inventory_context']['actions'].get('Equip'), 15))
        wait(lambda: state()['main_hand_item'] == 'theia.dev.training-sword', 15)
        desktop.key('Escape')
    wait(lambda: avatar()['sword_equipped'] and avatar()['motion'] == 'Ready', 15)
    screenshot('world-sidekick-equipped.png')
    desktop.key_state('w', True)
    try:
        armed_run = wait(lambda: (v if (v := avatar())['motion'] == 'Run' else None), 5)
        assert armed_run['sword_equipped'] and armed_run['sword_run_carry']
    finally:
        desktop.key_state('w', False)
    wait(lambda: avatar()['motion'] == 'Ready', 10)

    def angle(value):
        return math.atan2(math.sin(value), math.cos(value))

    def face_enemy():
        for _ in range(10):
            s = wait(lambda: (v if (v := state()).get('enemy_global') else None), 10)
            x, _, z = [b-a for a,b in zip(s['correction']['authority_feet'], s['enemy_global'])]
            goal = math.atan2(-x,-z)
            if abs(angle(goal-s['classic_facing']*math.tau/65536)) < .075:
                return math.hypot(x,z)
            width,height,_ = s['window']
            desktop.move(window,[width*.56/scale,height*.44/scale],scale)
            desktop.button(3,True)
            try:
                camera_yaw = state()['camera_angles'][0]
                desktop.look(round(max(-400,min(400,-angle(goal-camera_yaw)/.004))),0)
            finally:
                desktop.button(3,False)
            time.sleep(.2)
        raise AssertionError('Could not face the encounter target')

    for _ in range(55):
        distance = face_enemy()
        if distance <= 2.5:
            break
        desktop.hold_key('w', min(.5,max(.05,(distance-2.1)/6)))
        time.sleep(.1)
    else:
        raise AssertionError('Could not approach the encounter target')
    previous = state()['combat']['started']
    for offset in [(0,0), (0,-18), (12,-8), (-12,-8)] * 3:
        face_enemy()
        point = state()['enemy_screen']
        if point is None:
            continue
        desktop.key('BackSpace')
        click([point[i]+offset[i] for i in range(2)])
        time.sleep(.3)
        if state()['selected_hostile'] is not None:
            desktop.key('2')
            time.sleep(.35)
        if state()['combat']['started'] > previous:
            break
    else:
        raise AssertionError('No accepted Sword Slash on the nearby selected target')
    swing = wait(lambda: (v if (v := avatar())['attack_sequence'] is not None else None), 10)
    assert swing['sword_equipped'] and swing['motion'] in ('Combo A','Combo B','Combo C','Recover')
    screenshot('world-sidekick-sword-slash.png')
    wait(lambda: avatar()['attack_sequence'] is None and avatar()['motion'] == 'Ready', 10)
    (folder/'sidekick-combat.json').write_text(json.dumps(swing, indent=2))


def run(args):
    out=args.output.resolve(); out.mkdir(mode=0o700,parents=True,exist_ok=False)
    results=[]
    with Identity(out/'provider',Path('build/identity-sdk'),token_seconds=1800,interactive=True) as identity, Cluster(out/'cluster',Path('build/postgres-sdk')) as cluster:
        for resumed in ([False] if args.once else [False,True]):
            if resumed:cluster.restart()
            folder=out/('resumed' if resumed else 'fresh');folder.mkdir()
            game=folder/'game';game.mkdir()
            session=folder/'session'
            env={k:v for k,v in build_environment(os.environ).items() if not k.startswith('THEIA_')}
            env.update(DISPLAY=os.environ.get('DISPLAY', ':0'),XDG_RUNTIME_DIR=os.environ.get('XDG_RUNTIME_DIR', '/run/user/1000'),WGPU_BACKEND='vulkan',
                VK_INSTANCE_LAYERS='VK_LAYER_KHRONOS_validation',WGPU_VALIDATION='1',RUST_LOG='info',
                THEIA_DATABASE_URL=cluster.test_environment()['THEIA_TEST_DATABASE_URL'],
                THEIA_ACCOUNT_SESSION_SECONDS='1800',THEIA_OIDC_ISSUER=identity.issuer,
                THEIA_OIDC_CLIENT_ID=identity.client_id,THEIA_ACCOUNT_BIND=urllib.parse.urlsplit(identity.redirect).netloc,
                THEIA_TEST_BROWSER_ISSUER=identity.issuer,THEIA_TEST_BROWSER_REDIRECT=identity.redirect,
                THEIA_TEST_BROWSER_USER=identity.users[0][0],THEIA_TEST_BROWSER_PASSWORD=identity.users[0][1],
                BROWSER='/bin/false',
                THEIA_WORLD_INPUT_OS_QUALIFY=str(game),THEIA_ZONE_MAP_DIRECTORY=str(Path('build/covenant-seven-gentle-v2').resolve()))
            command=[sys.executable,'tools/account_population_playtest.py','--package',str(args.package.resolve()),
                '--players',str(args.players.resolve()),'--binaries',str(args.binaries.resolve()),
                '--output',str(session),'--parties','--window-size',('1280x700' if args.layout_check else '1920x1080'),
                '--fantasy-ui',str(args.fantasy_ui.resolve()),'--ui-preferences',str(folder/'interface.json'),
                '--gameplay-manifest',str(args.package.resolve()/'world/gameplay/gameplay.manifest.json')]
            if resumed: command += ['--test-window', '4/4']
            if args.chat_check: command += ['--chat-area', '7']
            desktop=Desktop(env['DISPLAY'])
            if not args.xtest_wheel:desktop.prepare_wheel()
            with (folder/'launcher.log').open('w') as log:
                process=subprocess.Popen(command,env=env,stdin=subprocess.PIPE,stdout=log,stderr=log)
                try:
                    def alive():
                        assert process.poll() is None, 'Launcher exited: '+str(folder/'launcher.log')
                    def state():
                        alive();return json.loads((game/'input-os.json').read_text())
                    def menu():
                        alive();return json.loads((session/'runtime/frontend-evidence.json').read_text())
                    initial=wait(lambda:state(),120)
                    pid=initial['pid'];window=wait(lambda:owned_window(pid),60)
                    desktop.focus(window)
                    wait(lambda: menu()['page']=='Login',30)
                    time.sleep(2)
                    def click_raw(label):
                        desktop.focus(window)
                        rect=menu()['widgets'][label]
                        desktop.move(window,[rect[0]+rect[2]/2,rect[1]+rect[3]/2],1)
                        time.sleep(.1);desktop.owned_focus(pointer=True)
                        desktop.button(1,True);time.sleep(.08);desktop.button(1,False);time.sleep(.3)
                    click = click_raw
                    def select_hero():
                        roster=json.loads((session/'runtime/frontend-state.json').read_text())['characters']
                        index=next(i for i,c in enumerate(roster) if c['name'].casefold()=='heroarden')
                        click(f'Select({index})')
                    def screenshot(name):
                        (game/'capture.request').write_text(name)
                        wait(lambda:(alive() or capture_ready(game/'input-os.png')),30)
                        (game/'input-os.png').rename(folder/name)
                        (folder/(name+'.json')).write_text(json.dumps(menu(),indent=2))
                    def layout_matrix(page):
                        if not args.layout_check or resumed:return
                        # Resize only this owned client to the single/half/quarter
                        # allocation sizes; this is layout evidence, not multiplayer load.
                        for label,width,height in [('single',3440,1400),('two',1720,1400),('four',1720,700)]:
                            desktop.owned_focus()
                            subprocess.run(['wmctrl','-i','-r',hex(window),'-e',f'0,0,30,{width},{height}'],check=True)
                            wait(lambda:abs(state()['window'][0]-width)<2 and abs(state()['window'][1]-height)<2,15)
                            time.sleep(2)
                            view=menu()['preview_continuity']
                            if view['viewport_visible']:
                                expected_viewport=view['viewport_pixels']
                                assert expected_viewport and min(expected_viewport[2:])>1
                                last_frame=view['frames']
                                for _ in range(20):
                                    def next_frame():
                                        continuity=menu()['preview_continuity']
                                        return continuity if continuity['frames']>last_frame else None
                                    view=wait(next_frame)
                                    assert view['viewport_pixels']==expected_viewport, (page,label,expected_viewport,view['viewport_pixels'])
                                    last_frame=view['frames']
                            screenshot(f'{page}-{label}.png')
                            for name,(x,y,w,h) in menu()['widgets'].items():
                                if name.startswith('Dye'): continue
                                if name.startswith('Appearance('): continue
                                assert x>=-1 and y>=-1 and x+w<=width+1 and y+h<=height+1, (page,label,name,[x,y,w,h])
                        subprocess.run(['wmctrl','-i','-r',hex(window),'-e','0,0,30,1920,1080'],check=True)
                        wait(lambda:abs(state()['window'][0]-1920)<2 and abs(state()['window'][1]-1080)<2,15)
                        time.sleep(2)
                    def type_name(value):
                        click('Name');desktop.key_state('Control_L',True);desktop.key('a');desktop.key_state('Control_L',False);desktop.key('BackSpace')
                        for char in value:
                            desktop.key({'-':'minus'}.get(char,char));time.sleep(.035)
                    def type_field(label, value):
                        click(label);desktop.key_state('Control_L',True);desktop.key('a');desktop.key_state('Control_L',False)
                        desktop.key('BackSpace')
                        for char in value:
                            shifted=char.isupper() or char=='_'
                            if shifted:desktop.key_state('Shift_L',True)
                            desktop.key({'-':'minus','_':'minus'}.get(char,char.lower()))
                            if shifted:desktop.key_state('Shift_L',False)
                            time.sleep(.025)
                    if not args.creation_only:
                        assert menu()['theme']['sprite_package']=='sprites-v3'
                        screenshot('login.png')
                        layout_matrix('login')
                        user_rect=menu()['widgets']['Username']; password_rect=menu()['widgets']['Account(Password)']
                        assert all(abs(user_rect[i]-password_rect[i])<1 for i in [2,3]), 'Login field sizes differ'
                        for label,filename in [('Account(Settings)','settings-link-hover.png'),('Account(Support)','support-link-hover.png'),('Exit','exit-link-hover.png'),('Account(Reveal)','eye-hover.png')]:
                            rect=menu()['widgets'][label]
                            desktop.move(window,[rect[0]+rect[2]/2,rect[1]+rect[3]/2],1);time.sleep(.2)
                            screenshot(filename)
                        click('Account(Settings)')
                        screenshot('settings-open.png')
                        footer_points={c['name']:c['point'] for c in menu()['theme']['kit']['footer']}
                        wait(lambda:any(c['name']=='vsync' for c in menu()['theme']['controls']),10)
                        def control(name):
                            item=wait(lambda:next((c for c in menu()['theme']['controls']+menu()['theme']['kit']['dropdowns']+menu()['theme']['kit']['footer'] if c['name']==name),None),10)
                            desktop.move(window,item['point'],1);time.sleep(.1);desktop.owned_focus(pointer=True)
                            desktop.button(1,True);time.sleep(.08);desktop.button(1,False);time.sleep(.4)
                        original_vsync=menu()['theme']['vsync']
                        control('vsync');wait(lambda:menu()['theme']['vsync']!=original_vsync)
                        desktop.key('space');wait(lambda:menu()['theme']['vsync']==original_vsync)
                        click('Account(Interface)')
                        control('scale');desktop.key('Home');wait(lambda:abs(menu()['theme']['scale']-.75)<.001)
                        desktop.key('End');wait(lambda:abs(menu()['theme']['scale']-1.5)<.001)
                        desktop.key('Home');time.sleep(.2)
                        for _ in range(5):desktop.key('Right');time.sleep(.1)
                        wait(lambda:abs(menu()['theme']['scale']-1.)<.001)
                        screenshot('settings.png')
                        for c in menu()['theme']['kit']['footer']:
                            assert max(abs(a-b) for a,b in zip(c['point'],footer_points[c['name']]))<1, 'Settings footer moved between tabs'
                        click('Account(Settings)');screenshot('graphics.png')
                        control('fps-menu');click('Account(Cap(120))');control('apply')
                        control('fps-menu');click('Account(Cap(30))');control('cancel')
                        wait(lambda:menu()['theme']['frame_cap']==120)
                        click('Account(Settings)');control('fps-menu');click('Account(Cap(60))')
                        control('view-menu');click('Account(Distance(Nearby))');control('ok')
                        click('Account(Support)');screenshot('support.png');click('Account(Close)')
                    type_field('Username',identity.users[0][0])
                    if not resumed and not args.creation_only:
                        type_field('Account(Password)','incorrect-password')
                        click('Account(Reveal)');screenshot('password-eye.png');click('Account(Reveal)')
                        click('Login')
                        wait(lambda:'Sign-in failed' in menu()['message'],30)
                        screenshot('login-retry.png')
                    type_field('Account(Password)',identity.users[0][1])
                    screenshot('masked-password.png')
                    x,y,w,h=menu()['widgets']['Username']
                    with Image.open(folder/'masked-password.png') as shot:
                        field=shot.convert('RGB').crop((round(x+48),round(y+8),round(x+w-16),round(y+h-8)))
                        assert sum(min(pixel)>160 for pixel in field.getdata())>50, 'Username is covered by its field artwork'
                    click('Login')
                    wait(lambda:menu()['page']=='Characters',60)
                    desktop.focus(window)
                    if resumed:
                        wait(lambda:menu()['preview_ready'],45)
                    else:
                        assert menu()['character_count']==0 and not menu()['preview_visible'] and not menu()['preview_ready']
                        assert 'Enter' in menu()['disabled']
                        click('New');wait(lambda:menu()['page']=='Create')
                        wait(lambda:menu()['preview_ready'],45)
                        click('Back');wait(lambda:menu()['page']=='Characters')
                        assert not menu()['preview_visible'] and 'Enter' in menu()['disabled']
                    screenshot('characters.png')
                    if not resumed:
                        click('New');wait(lambda:menu()['page']=='Create')
                        wait(lambda:menu()['preview_ready'],45)
                        wait(lambda:menu()['appearance'].get('race')==0)
                        screenshot('creation-covenant.png')
                        click('Faction(Dominion)')
                        wait(lambda:menu()['appearance'].get('race')==4)
                        click('Race(5)')
                        wait(lambda:menu()['appearance'].get('race')==5 and menu()['preview_ready'],45)
                        click('Sex(Female)')
                        click('Swatch(0)')
                        click('Category(1)')
                        wait(lambda:'Part(1)' in menu()['widgets'])
                        click('Part(1)')
                        wait(lambda:menu()['appearance']['parts'][0]>0 and menu()['preview_ready'],45)
                        wait(lambda: menu()['thumbnails'] >= 2,30)
                        screenshot('creation-dominion.png')
                        expected=menu()['appearance']
                        assert expected['schema']==4 and expected['female'] and expected['colours'][0]>0
                        x,y=state()['window'][:2]
                        centre=[x*.5,y*.46]
                        desktop.move(window,centre,1)
                        initial_yaw=menu()['preview_yaw']
                        desktop.button(3,True)
                        for dx in (20,40,60,80):
                            desktop.move(window,[centre[0]+dx,centre[1]],1)
                            time.sleep(.04)
                        desktop.button(3,False)
                        wait(lambda:abs(menu()['preview_yaw']-initial_yaw)>.1)
                        initial_zoom=menu()['preview_zoom']
                        if args.xtest_wheel:
                            desktop.button(4,True);desktop.button(4,False)
                        else:
                            desktop.scroll(1)
                        wait(lambda:menu()['preview_zoom']>initial_zoom)
                        layout_matrix('creation')
                        type_name('bad--name');click('Create')
                        wait(lambda:menu()['invalid_name'])
                        screenshot('invalid-name.png')
                        type_name('');wait(lambda:not menu()['invalid_name'])
                        type_name('bad--name');wait(lambda:menu()['invalid_name'])
                        time.sleep(.5)
                        assert menu()['page']=='Create'
                        type_name('Heroarden');wait(lambda:not menu()['invalid_name']);screenshot('creation.png')
                        # Native EditableText glyphs must remain above the field artwork.
                        x,y,w,h=menu()['widgets']['Name']
                        with Image.open(folder/'creation.png') as shot:
                            field=shot.convert('RGB').crop((round(x+8),round(y+6),round(x+w-8),round(y+h-6)))
                            assert sum(min(pixel)>160 for pixel in field.getdata())>100, 'Character name is covered by its field artwork'
                        click('Create')
                        wait(lambda:menu()['page']=='Characters')
                        screenshot('saved-character.png')
                        assert expected==menu()['appearance'], 'The saved wardrobe differs from the preview'
                        click('New');wait(lambda:menu()['page']=='Create')
                        type_name('Oakwarden');wait(lambda:menu()['preview_ready']);click('Create');wait(lambda:menu()['page']=='Characters')
                        select_hero();wait(lambda:menu()['appearance']==expected)
                        screenshot('two-saved-characters.png')
                        # A ready character must stay visible while native UI pipelines change.
                        wait(lambda:menu()['preview_ready'])
                        for _ in range(20):
                            assert menu()['preview_ready'] and menu()['preview_visible']
                            time.sleep(.1)
                        for name in ([] if args.quick else ['Birchwarden','Elmwarden','Ashwarden','Pinewarden','Firwarden','Yewwarden']):
                            click('New');wait(lambda:menu()['page']=='Create')
                            type_name(name);wait(lambda:menu()['preview_ready']);click('Create');wait(lambda:menu()['page']=='Characters')
                        select_hero();wait(lambda:menu()['appearance']==expected)
                        assert menu()['character_count']==(2 if args.quick else 8)
                        assert ('New' in menu()['disabled']) == (not args.quick)
                        screenshot('full-roster.png')
                        layout_matrix('roster')
                    else:
                        select_hero();wait(lambda:menu()['appearance']==expected)
                        assert menu()['character_count']==(2 if args.quick else 8)
                        assert ('New' in menu()['disabled']) == (not args.quick)
                        screenshot('restored-character.png')
                    wait(lambda:menu()['preview_ready'])
                    if not args.frontend_only:
                        click('Enter')
                        observed=wait(lambda:state() if state().get('connected') and state().get('loading',{}).get('phase')=='Playing' else None,120)
                        assert observed['player_portrait']['ready'] and observed['player_portrait']['gpu_ready'] and observed['player_portrait']['hud_uses_snapshot'], 'World became ready before the portrait'
                        assert observed['player_portrait']['face_extent']==.4
                        assert observed['loading']['entered_with']['portrait']
                        assert observed['pid']==pid and owned_window(pid)==window,'The game window was replaced'
                        assert any(h['local'] and h['ready'] and h['appearance']==expected for h in observed.get('sidekick_players',[])), 'Appearance changed on entry'
                        desktop.key_state('w',True)
                        try:
                            wait(lambda:any(h['local'] and h['motion'] in ('Walk','Run') for h in state().get('sidekick_players',[])),15)
                        finally:
                            desktop.key_state('w',False)
                        if args.sidekick_combat:
                            sidekick_combat_check(desktop, window, state, screenshot, folder)
                        portrait=wait(lambda: state().get('player_portrait',{}).get('ready') and not state()['player_portrait']['camera_active'],45)
                        snapshot=state()['player_portrait']
                        assert snapshot['appearance']==expected and snapshot['captures']==1
                        assert not snapshot['camera_active']
                        wait(lambda: capture_ready(game/'player-portrait.png'),15)
                        portrait_bytes=(game/'player-portrait.png').read_bytes()
                        with Image.open(game/'player-portrait.png') as face:
                            assert face.size==(256,256) and len(set(face.convert('RGB').getdata()))>100
                        time.sleep(1)
                        assert state()['player_portrait']['captures']==1
                        assert (game/'player-portrait.png').read_bytes()==portrait_bytes

                        desktop.focus(window);desktop.hold_key('q',.4)
                        screenshot('world.png')
                        portrait=wait(lambda: state()['player_portrait'] if state()['player_portrait'].get('hud_uses_snapshot') else None,15)
                        assert not portrait['camera_retained']
                        x,y,pw,ph=portrait['hud_rect']
                        box=(round(x),round(y),round(x+pw),round(y+ph))
                        with Image.open(folder/'world.png') as shot, Image.open(game/'player-portrait.png') as face:
                            actual=shot.convert('RGB').crop(box)
                            wanted=face.convert('RGB').resize(actual.size,Image.Resampling.BILINEAR)
                            w0,h0=actual.size
                            centre=(round(w0*.3),round(h0*.3),round(w0*.7),round(h0*.7))
                            error=ImageStat.Stat(ImageChops.difference(actual.crop(centre),wanted.crop(centre))).mean
                            assert max(error)<20, ('HUD does not display the captured face',error)
                        (folder/'portrait-check.json').write_text(json.dumps(dict(snapshot=portrait,hud_pixel_mean_error=error),indent=2))
                        w,h,scale=state()['window']
                        desktop.click(window,[60,h/scale-340],scale,1);time.sleep(.4);screenshot('world-chat.png')
                        desktop.click(window,[158,h/scale-340],scale,1);time.sleep(.4)
                        desktop.key('F10');time.sleep(.7);screenshot('world-settings.png')
                        graphics=next(b for b in state()['interface']['buttons'] if b['action']=='graphics')
                        desktop.click(window,graphics['point'],1,1);time.sleep(.5);screenshot('world-graphics.png')
                        desktop.key('F10');time.sleep(.2)
                        assert not state()['interface']['open']
                        for key,name in [('i','inventory'),('j','journal'),('p','abilities'),('o','party')]:
                            desktop.key(key);time.sleep(.7)
                            if name=='inventory':assert state()['inventory_open']
                            if name=='abilities':assert state()['ability_book']['open']
                            if name=='party':assert state()['party']['open']
                            screenshot('world-'+name+'.png')
                            desktop.key(key);time.sleep(.2)
                        desktop.click(window,[w/scale-35,h/scale-34],scale,1);time.sleep(.5);screenshot('world-menu.png')
                        desktop.key('Escape')
                        if args.chat_check:
                            from qualify_chat_composer import qualify
                            saved_name=next(c['name'] for c in json.loads((session/'runtime/frontend-state.json').read_text())['characters'] if c['name'].casefold()=='heroarden')
                            chat_result=qualify(desktop,window,state,screenshot,saved_name)
                    results.append(dict(sprite_package='sprites-v3',native_password_login=True,settings_apply_cancel=not args.creation_only,roster_count=len(json.loads((session/'runtime/frontend-state.json').read_text())['characters']),resumed=resumed,pid=pid,window=window,same_window=True,appearance=expected,playing=not args.frontend_only,layout_check=args.layout_check))
                    if args.chat_check: results[-1]['chat']=chat_result
                    print(json.dumps(results[-1]),flush=True)
                finally:
                    if desktop:desktop.close()
                    if process.poll() is None:
                        process.stdin.close()
                        try:process.wait(timeout=25)
                        except subprocess.TimeoutExpired:process.kill();process.wait()
                diagnostics=check_gpu_diagnostics((folder/'launcher.log').read_text(),allow_surface_resize=True)
                results[-1]['surface_resize_diagnostics']=diagnostics
                for path in folder.rglob('*'):
                    if path.is_file() and path.suffix in ('.json','.log'):
                        text=path.read_text(errors='replace')
                        assert identity.users[0][1] not in text, 'Credential appeared in diagnostic output'
    (out/'qualification.json').write_text(json.dumps(dict(results=results),indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    p.add_argument('--package',type=Path,default=Path('build/modular-hero-v1/native-final-v2/fresh/package'))
    p.add_argument('--players',type=Path,default=Path('build/modular-hero-v2/art'))
    p.add_argument('--binaries',type=Path,default=Path('target/release'))
    p.add_argument('--fantasy-ui',type=Path,default=Path('build/sidekick-lab/game-hud'))
    p.add_argument('--layout-check',action='store_true')
    p.add_argument('--frontend-only',action='store_true',help='Qualify menus/preview without entering the world')
    p.add_argument('--chat-check',action='store_true',help='Exercise real account Say/Area composer after world entry')
    p.add_argument('--once',action='store_true')
    p.add_argument('--quick',action='store_true',help='Use two characters for focused UI/entry checks; skip the already-qualified eight-slot quota')
    p.add_argument('--xtest-wheel',action='store_true',help='Use XTest wheel buttons on an isolated X11 display')
    p.add_argument('--sidekick-combat',action='store_true',help='Equip the sword and verify Sword Slash on the Millhaven fixture')
    p.add_argument('--creation-only',action='store_true',help='Skip unchanged login/settings matrix for focused creation refinement')
    args=p.parse_args()
    if (args.chat_check or args.sidekick_combat) and args.frontend_only: p.error('Chat and combat checks require world entry')
    run(args)
