"""Audit the continental scenery and the placements admitted by Zone Studio.

Use the same 8 m region mask as terrain authoring. A tree or cliff is counted
by the asset name and by its origin, even if its canopy or face spans a border.
"""
import argparse
from collections import Counter
import math
from pathlib import Path
import re

import numpy as np

from covenant_continent import CODES, CURRENT_DRAFT, FULL, NAMES, Continent
from covenant_encounters import admitted_field
from covenant_library import read, write


def audit_routes(realm, zone, rows, region):
    """Measure content along actual street lines, including cross-border roads.

    Nearest-site distances are sampled straight-line distances, not walking
    times. A quest start is counted at its giver exactly once. Intermediate
    objectives can take the same player through several other provinces.
    """
    landmarks = read(realm/'map/overview.json')['landmarks']
    sites = [p['xz'] for p in landmarks]
    for x,z in sites:
        rows[region(x,z)]['landmarks'] += 1
    speakers = {m['definition']:m['position'][::2] for m in zone['markers'] if m['kind']=='npc'}
    sites.extend(speakers.values())
    objectives = [Counter() for _ in rows]
    for q in read(realm/'playtest/world/gameplay/quest.json')['quests']:
        start = region(*speakers[q['giver']])
        rows[start]['quest_starts'] += 1
        objectives[start].update(o['kind'] for stage in q['stages'] for o in stage['objectives'])
    sites = np.array(sites)
    for path in zone['paths']:
        if path['kind'] != 'road':
            continue
        line = [point[::2] for point in path['points']]
        for (x,z),(u,v) in zip(line,line[1:]):
            length = math.hypot(u-x,v-z)
            n = max(1,math.ceil(length/20))
            for step in range(n):
                t = (step+.5)/n
                a,b = x+t*(u-x),z+t*(v-z)
                row = rows[region(a,b)]
                row['road_m'] += length/n
                distance = math.sqrt(((sites[:,0]-a)**2+(sites[:,1]-b)**2).min())
                row['furthest_road_sample_m'] = max(row['furthest_road_sample_m'],round(distance))
    for row in rows:
        row.setdefault('enemies', 0)
        row.setdefault('wildlife', 0)
        row['road_m'] = round(row['road_m'],1)
        row.setdefault('quest_starts',0)
    return objectives


def review(realm):
    updated = (realm/'terrain/regions.npy').is_file()
    ground = Continent((realm if updated else realm.parent)/'terrain')
    codes = CODES+['AR'] if updated else CODES
    region_names = NAMES+['Ashen Reach'] if updated else NAMES
    play = realm/'playtest'
    zone = read(play/'zone.json')
    export = read(play/'population-export.json')['population_export']
    if not export['passed']:
        raise ValueError('Population has not been admitted')
    enemies, fauna = admitted_field(play, zone, export)
    layer, = (realm/'scenery').glob('*.layer.json')
    layer = read(layer)
    assets = {item['id']:item['name'] for item in read(realm/'scenery/catalog.json')['assets']}
    names = [assets[key].lower() for key in layer['assets']]
    trees = {i for i,name in enumerate(names) if re.search(r'\btree\b',name)
             and not re.search(r'\b(log|branch|stump|house|base|fallen|trunk|roots?)\b',name)}
    cliffs = {i for i,name in enumerate(names) if re.search(r'\bcliff\b',name)}
    rows = [Counter() for _ in range(len(codes)+1)]
    def region(x,z):
        return int(ground.mask[int(z//8),int(x//8)])
    occupied = np.zeros((125,125),dtype=bool)
    ox,_,oz = layer['origin']
    for index,dx,_,dz,*_ in layer['instances']:
        x,z = dx+ox,dz+oz
        row = rows[region(x,z)]
        row['scenery'] += 1
        row['trees'] += index in trees
        row['cliffs'] += index in cliffs
        occupied[int(z//128),int(x//128)] = True
    for field,kind in [(enemies,'enemies'),(fauna,'wildlife')]:
        for _,x,z in field:
            rows[region(x,z)][kind] += 1
    for marker in zone['markers']:
        if marker['kind']=='npc':
            x,_,z = marker['position']
            rows[region(x,z)]['contacts'] += 1
    objectives = audit_routes(realm,zone,rows,region)
    # Exclude water and mixed chunks. Record the coordinates for visual review,
    # since a pasture, parade square or lake may be intentionally empty.
    gaps = []
    for j,i in zip(*np.where(~occupied)):
        j,i = int(j),int(i)
        patch = ground.mask[j*16:j*16+16,i*16:i*16+16]
        k = int(patch[0,0])
        if k and np.all(patch==k) and ground.samples[j*64:j*64+64,i*64:i*64+64].min()>0:
            gaps.append([codes[k-1],i*128+64,j*128+64])
    return dict(zones={code:dict(name=name,**row) for code,name,row in
                       zip(codes,region_names,rows[1:],strict=True)}, outside=rows[0], empty_chunks=gaps,
                objectives_by_start=dict(zip(['outside',*codes],objectives,strict=True)))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--realm',type=Path,default=FULL/CURRENT_DRAFT)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    write(args.output,review(args.realm))
