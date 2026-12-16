"""Local orientation chart, 4 metres per texel to match the 256 m HUD view."""
import hashlib
import math

from PIL import ImageDraw

from covenant_streets import HOUSES, shift


def local_chart(image, scene, dest):
    draw = ImageDraw.Draw(image,'RGBA')
    # Same sites and roads as the atlas, fine enough for wayfinding on foot.
    for px,_,pz,r,h in scene.trunks:
        x,z = (px+scene.x0)/4,(pz+scene.z0)/4
        width = max(.45,min(1.6,r*3))
        draw.ellipse((x-width,z-width,x+width,z+width),fill=(26,58,34,159))
        draw.point((x,z),fill=(120,158,88,175))
    for x,z,rx,rz in [(1176,3664,32,20),(1465,3629,24,24)]:
        draw.ellipse(((x-rx)/4,(z-rz)/4,(x+rx)/4,(z+rz)/4),fill=(47,122,158))
    for path in scene.zone['paths']:
        if path['kind']=='stream':
            draw.line([(x/4,z/4) for x,_,z in path['points']],(55,130,165),4)
    for road in scene.roads:
        points = [(x/4,z/4) for x,_,z in road['points']]
        width = 1 if road['width_metres']<5.5 else 2
        draw.line(points,(106,73,47,165),width+2)
        draw.line(points,(244,199,129),width)
    # On the 256 m chart, a courtyard is about twelve texels wide. Tint
    # the ground and continue the access lane between the gate posts.
    for row in scene.waysides:
        if not row.get('big'):
            continue
        x, z, yaw = row['x'], row['z'], row['yaw']
        ruin = row['landmark'] in ('abbey', 'barrows')
        yard = [shift(x, z, yaw, u, v) for u, v in [(-22,-24),(-22,22),(22,22),(22,-24)]]
        draw.polygon([(u/4, v/4) for u,v in yard],
                     fill=(110,106,102,110) if ruin else (192,137,78,108))
        u, v = row['track'][-1]
        draw.line((u/4,v/4,x/4,z/4),(241,200,142,184),1)
    structures = HOUSES | set('watch cabin treehall keep lodge spire gate curtain platform derrick '
                               'hoist gazebo flood barn mine jets shrine elder tent coop'.split())
    stone = {'mine wall','crag','shelf','timbers','arch','abbeywall','abbeycorner','gap','ruin','ruinarch'}
    for label,u,v,yaw,w,d,_,_ in scene.solids:
        roof = label in structures or label.startswith('kingdom/SM_Bld_')
        if roof or label in stone:
            corners = [shift(u,v,yaw,dx*w,dz*d) for dx,dz in [(-1,-1),(-1,1),(1,1),(1,-1)]]
            points = [(round(a/4),round(b/4)) for a,b in corners]
            draw.polygon(points,(74,53,39) if roof else (89,92,89))
            if roof:
                draw.line(points[1:3],(206,125,75),max(1,math.ceil(d/5)))
    image.convert('RGBA').save(dest/'local.png')
    raw = (dest/'local.png').read_bytes()
    if len(raw)>8*1024**2:
        raise ValueError('Covenant local chart exceeds the client limit')
    return list(hashlib.sha256(raw).digest())
