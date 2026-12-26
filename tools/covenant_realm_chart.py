"""Generate the in-game atlas and HUD chart from the baked roads, elevations and colliders."""
import hashlib
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from covenant_atlas import _compass
from covenant_campaign import write
from covenant_continent import BOUNDS, PORT, ROYAL


def relief(g):
    h = g.samples[2::4,2::4]
    dz,dx = np.gradient(h,8.)
    shade = np.clip((dx*.55+dz*.8+.7)/np.sqrt(1+dx*dx+dz*dz)-.63,-.72,.5)
    moisture = np.sin(h*.06)*6+np.sin(h*.14+dx)*4
    stone = np.clip((np.hypot(dx,dz)-.35)*1.6+np.maximum(0,h-240)/240,0,1)
    def climate(ids):
        mask = Image.fromarray(np.isin(g.mask, ids).astype('uint8') * 255)
        return np.asarray(mask.filter(ImageFilter.GaussianBlur(20)), dtype=np.float32) / 255

    forest = climate([10,11,12,20])
    plain = climate([1,3,13,14,19])
    soil = np.stack([150-53*forest+24*plain,160-19*forest+8*plain,96-4*forest],axis=-1)
    rgb = soil+(np.array([152,137,117])-soil)*stone[:,:,None]
    rgb += np.clip((h-365)/135,0,1)[:,:,None]*85
    rgb += (shade*96+moisture)[:,:,None]
    coast = Image.fromarray((h>=.77).astype('uint8')*255)
    surf = np.asarray(coast.filter(ImageFilter.GaussianBlur(14)))/255.
    foam = np.asarray(coast.filter(ImageFilter.GaussianBlur(2)))/255.
    sea = np.array([22,57,76])+surf[:,:,None]*[34,139,139]+foam[:,:,None]*[180,136,90]
    rgb[h<.77] = sea[h<.77]
    return Image.fromarray(np.clip(rgb,0,255).astype('uint8')).convert('RGBA')


def chart(dest,zone,g,layer,landmarks, *, label_alliances=None):
    # The world geometry and relief are shared. Put restricted names and pins
    # in the live UI only, including the major destination's gold diamond.
    rules = label_alliances or {}
    def label(row, region):
        return dict(row, alliance=rules[region]) if region in rules else row
    names = zone['imported_terrain']['regions']['map']['names']
    regions = [label(row, row['id']) for row in names]
    landmarks = [label(row, int(g.mask[int(row['xz'][1]//8), int(row['xz'][0]//8)]))
                 for row in landmarks]
    dest.mkdir()
    image = relief(g)
    x0,_,z0 = zone['origin']
    draw = ImageDraw.Draw(image,'RGBA')
    for x,y,z,r,h in layer['trunks']:
        if r>1.4:
            continue
        p = ((x+x0)/8,(z+z0)/8)
        draw.point(p,fill=(28,76,47,157))
    for path in zone['paths']:
        if path['kind']=='stream':
            draw.line([(x/8,z/8) for x,_,z in path['points']],fill=(51,136,168),width=3)
    for k in (0,1):
        for path in zone['paths']:
            if path['kind']!='road':
                continue
            w = 1+int(path['width_metres']>=7)
            draw.line([(x/8,z/8) for x,_,z in path['points']],
                      fill=[(107,77,45,180),(246,208,134,255)][k],width=w+2*(1-k),joint='curve')
    for body in layer['objects']:
        x,y,z = body['center']
        w,h,d = body['size']
        if max(w,d)<3:
            continue
        a = math.atan2(body['rotation'][1],body['rotation'][3])*2
        c,s = math.cos(a),math.sin(a)
        building = [((x+x0+i*w*c/2+j*d*s/2)/8,(z+z0-i*w*s/2+j*d*c/2)/8)
                    for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        draw.polygon(building,fill=(103,70,54) if h>2 else (204,164,110))
    for spot in (ROYAL,(PORT[0]-268,PORT[1])):
        u,v = (x/8 for x in spot)
        draw.ellipse((u-1,v-1,u+1,v+1),fill=(251,231,157))
    local = dest/'local.png'
    image.save(local)
    for mark in landmarks:
        if mark['major'] and 'alliance' not in mark:
            x,y = [v/8 for v in mark['xz']]
            draw.polygon([(x,y-7),(x+6,y),(x,y+7),(x-6,y)],(251,210,101),outline=(71,45,33),width=2)
            draw.ellipse((x-2,y-2,x+2,y+2),fill=(160,64,32))
    _compass(image, 260, 1620)
    image.save(dest/'overview.png')
    Image.fromarray(g.mask).convert('RGBA').save(dest/'regions.png')
    source = zone['imported_terrain']
    write(dest/'overview.json',dict(schema=2,title='The Covenant Realm',bounds=BOUNDS,
          entry_pitch_degrees=12,north_positive_z=False,landmarks=landmarks,
          local_chart_sha256=list(hashlib.sha256(local.read_bytes()).digest()),
          regions=regions,terrain_identity=source['identity']))
