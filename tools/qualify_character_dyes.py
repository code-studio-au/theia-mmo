"""Real native dye controls and skin-colour previews; persistence/entry checked by caller."""
import json
import time
import subprocess
from PIL import Image, ImageChops, ImageStat
from qualify_world_input_os import wait


def exercise(click,menu,screenshot,desktop,window,folder):
    def ready():
        s=menu()
        return s if s['preview_ready'] and any(h['appearance']==s['appearance'] for h in s['modular_heroes']) else None
    def texture():
        s=wait(ready,45)
        return next(h['dye_texture'] for h in s['modular_heroes'] if h['appearance']==s['appearance'])
    click('Appearance(0, 0)')
    click('Category(Face)');click('Appearance(1, 0)')
    click('Category(Headwear)');click('Appearance(18, 28)')
    click('Category(Outfit)');click('Appearance(8, 4)')
    click('Category(Face)');click('Appearance(4, 0)')
    wait(lambda:menu()['options']['skin_atlas']=='appearance-options-body-0-skin-0.png',30)
    wait(ready);screenshot('skin-options-light.png')
    rect=menu()['widgets']['Appearance(1, 0)']
    click('Appearance(4, 11)')
    wait(lambda:menu()['options']['skin_atlas']=='appearance-options-body-0-skin-11.png',30)
    wait(ready);screenshot('skin-options-dark.png')
    x,y,w,h=rect;box=(round(x+8),round(y+8),round(x+w-8),round(y+h-8))
    a=Image.open(folder/'skin-options-light.png').convert('RGB').crop(box)
    b=Image.open(folder/'skin-options-dark.png').convert('RGB').crop(box)
    skin_error=ImageStat.Stat(ImageChops.difference(a,b)).mean
    assert max(skin_error)>8,('Thumbnail did not visibly follow skin selection',skin_error)
    click('Category(Outfit)');click('DyeReset(true)');wait(ready)
    assert menu()['appearance']['dyes']==[None]*7 and texture() is None
    screenshot('dyes-original.png')
    presets=[[155,37,42],[214,112,35],[225,186,74],[58,112,68],[41,133,132],[48,88,155],[113,65,147]]
    same_texture=None
    for channel,colour in enumerate(presets):
        click(f'DyeChannel({channel})');click(f'DyePreset({channel})')
        wait(ready)
        assert menu()['appearance']['dyes'][channel]==colour
        handle=texture()
        if same_texture is None:same_texture=handle
        assert handle==same_texture,'Dye edits allocated another texture'
    click('DyeChannel(0)')
    for channel,fraction in enumerate((.17,.73,.41)):
        for _ in range(20):
            rect=next(c['rect'] for c in menu()['dye_controls'] if c['channel']==channel)
            pane=menu()['options']['colours']['rect']
            if rect[1]>=pane[1] and rect[1]+rect[3]<=pane[1]+pane[3]:break
            desktop.move(window,[pane[0]+pane[2]/2,pane[1]+pane[3]/2],1)
            desktop.scroll(-2 if rect[1]>pane[1] else 2)
        else:raise AssertionError('Cannot reach dye slider')
        x,y,w,h=rect;desktop.move(window,[x+8+(w-16)*fraction,y+h/2],1)
        desktop.button(1,True);desktop.button(1,False)
        wait(lambda:abs(menu()['appearance']['dyes'][0][channel]-round(255*fraction))<=3)
    wait(ready);assert texture()==same_texture
    custom=list(menu()['appearance']['dyes'][0]);screenshot('dyes-custom.png')
    click('DyeReset(false)');wait(ready)
    assert menu()['appearance']['dyes'][0] is None
    assert menu()['appearance']['dyes'][1:]==presets[1:]
    click('DyePreset(0)');wait(ready)
    assert texture()==same_texture
    screenshot('dyes-finished.png')
    # Full-height product preview: every part of the styled picker is visible.
    subprocess.run(['wmctrl','-i','-r',hex(window),'-e','0,0,30,1920,1080'],check=True)
    wait(lambda: menu()['options']['rect'][2]>400,20);time.sleep(1)
    for _ in range(15):
        pane=menu()['options']['colours']
        if pane['scroll']<1:break
        r=pane['rect'];desktop.move(window,[r[0]+r[2]/2,r[1]+r[3]/2],1);desktop.scroll(8)
    screenshot('dye-ui-preview.png')
    (folder/'dye-check.json').write_text(json.dumps(dict(skin_thumbnail_pixel_difference=skin_error,custom_rgb=custom,appearance=menu()['appearance'],texture_reused=True),indent=2))
