"""Thin seasonal edges bind paths, orchard banks and structures to the ground."""
from random import Random
import math

from covenant_streets import HOUSES, shift


def soften(scene):
    rng = Random(1491)
    for name,x,z,yaw,w,d,_,_ in scene.solids[:]:
        if name not in HOUSES | {'gate','keep','lodge','cabin','watch','ruin','gap','platform','spire'}:
            continue
        # Leave the middle of every side open at stairs and doorways.
        if w<1.5 or d<1.5:
            continue
        region = scene.ground.mask[int(z//8),int(x//8)]
        cold = region == 4
        meadow = region in (10,11)
        formal = region == 3
        for i in (-1,1):
            for j in (-1,1):
                u,v = shift(x,z,yaw,i*(w+.7),j*(d+.58))
                if rng.random()<.25:
                    continue
                if cold:
                    for _ in range(3):
                        scene.put('chips',u+rng.uniform(-.8,.8),v+rng.uniform(-.9,.9),
                                  rng.randrange(360),rng.uniform(1,1.83),sink=.17)
                    scene.put('boulder',u,v,yaw,.58,sink=1.08)
                    continue
                scene.put('grasses',u,v,rng.randrange(360),rng.uniform(.74,1.3),sink=.24)
                mix = ('fern','lily','violet','orchid') if meadow else ('lily','grasses','aster','posy')
                scene.knot(u,v,3,mix,.94)
                if formal:
                    scene.put('hedge',u,v,yaw,.79,sink=.09)
                elif rng.random()<.53:
                    scene.put('shrub',u,v,rng.randrange(360),rng.uniform(.6,.98),sink=.18)

    # Sparse strands along the scuffed shoulder of clear roads, before forest edges.
    for path in scene.roads:
        line = path['points']
        if len(line)<18:
            continue
        for a,b in zip(line,line[1:]):
            x,z = a[::2]
            if any(math.hypot(x-u,z-v) < r for u,v,r in scene.clearings):
                continue
            yaw = math.degrees(math.atan2(b[0]-x,b[2]-z))
            for s in (-1,1):
                u,v = shift(x,z,yaw,s*(path['width_metres']*.64+rng.uniform(.3,1.3)),rng.uniform(-1,3))
                if rng.random()<.36:
                    scene.put('chips',u,v,yaw,rng.uniform(.65,1.2),sink=.15)
                if rng.random()<.52 and scene.ground(u,v)<180:
                    scene.put('grasses',u,v,rng.randrange(360),rng.uniform(.68,1.42),sink=.26)
                    if rng.random()<.29:
                        scene.put(rng.choice(('aster','lily','posy')),u+.3,v+.33,yaw,.87,sink=.09)
