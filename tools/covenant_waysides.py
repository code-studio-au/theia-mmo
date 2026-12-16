"""Small places between settlements, following the survey of the roads."""
import math
import re
from collections import defaultdict
from random import Random

import numpy as np

from covenant_streets import shift

# Read from origin to destination. The first interregional road is the freight route.
ROUNDS = {
    'Millhaven to Stoneford freight road':
        'straw gleaners ford break woodcutters ruined yard post inn wheel pyre traders ford',
    'The Crownway':'traders first-king ruined toll pilgrim hunters post inn first-king court',
    'The Copper Road':'gleaners wheel post woodcutters bronze ford miners winch ruined',
    'Upper haul road':'winch',
    'Embassy road':'inn ruined break post wheel beacon ford',
    'East boundary track':'pilgrim',
    'The Glade Road':'post break ruined ford gatherers canopy court well garden root',
    'Press lane':'garden',
    'The Ridgewatch road':'canopy hunters root well ruined beacon',
    'Slate spur':'hunters',
    'Salt and slate road':'miners toll bronze woodcutters winch ruined post break beacon traders ford',
    'The royal circuit':'pilgrim',
}


def stop(r, kind, x, z, yaw):
    def at(u=0,v=0):
        return shift(x,z,yaw,u,v)
    def put(name,u,v,s=1,turn=0,**kw):
        return r.put(name,*at(u,v),yaw+turn,s,**kw)
    def stock(u,v,goods):
        r.stock(*at(u,v),yaw,goods)
    def camp():
        put('tent',-3,-1,1.52,31,solid=True)
        put('tent',2,-3,1.3,-15,solid=True)
        put('coal',.15,1,1.34)
        put('seat',0,2.5,1.05,176)
        stock(-3,3,'wine')
    r.paint(x,z,9,'dirt',.81)
    r.path([at(),at(0,13)],4.,blend=.52)
    if kind in ('wheel','break'):
        put('wreck',0,2,1.19,59,solid=True)
        stock(4,3,'cargo')
        put('bin',-2,4,turn=38)
        put('bucket',-3,1,turn=-17)
        put('cask',-1,-1)
        put('sack',2,6)
        put('handcart',-1,-4,1.13,37,solid=True)
    elif kind in ('gleaners','garden','straw'):
        r.field(x,z,3 if kind=='garden' else 7,3 if kind=='garden' else 6,
                yaw,['plum','apricot'] if kind=='garden' else None)
        put('thatch',8,3,1.08,25,solid=True)
        put('cart',-4,9,1,72,solid=True)
        stock(3,8,'produce' if kind=='garden' else 'grain')
        r.knot(*at(0,8),8,('sunflower','posy','grasses'),1.8)
    elif kind in ('hunters','pilgrim','miners','gatherers'):
        camp()
        if kind=='miners':
            put('orecart',3.5,3,1.3,64,solid=True)
            for i in range(9):
                put('ore',2.3+i*.32,5+.2*(i%3),1.41,38*i,sink=.09)
        elif kind=='hunters':
            stock(4,3,'timber')
            put('post',4,-3,1.53)
        elif kind=='gatherers':
            stock(4,4,'produce')
            put('ward',6,1,1.14)
        else:
            put('totem',4,2,1.32,solid=True)
    elif kind in ('inn','toll','yard','traders'):
        name = {'inn':'inn','toll':'turret','yard':'barn','traders':'shelter'}[kind]
        r.house(name,*at(0,-2.5),yaw,.91)
        put('coach',-7,5,1.12,32,solid=True)
        put('hitch',-1,7,1,101,sink=.3)
        put('lamp',-4,6,1.36,sink=.39)
        stock(4,5,'grain')
        r.meal(*at(7,3),yaw-18)
        r.fence(at(7,-6),at(10,0),'rails')
        r.fringe(at(8,-5),at(11,1))
    elif kind in ('bronze','first-king','ford','court','root','well'):
        if kind=='first-king':
            from covenant_seats import statue
            statue(r,x,z,yaw,'regent',2.14)
            put('rosette',0,0,1.22,sink=.23)
        elif kind=='bronze':
            put('elder',0,0,1.24,solid=True)
        elif kind=='ford':
            put('ruin',0,-3,1.28,55,solid=True)
            put('well',0,2,1.32,23,solid=True)
            put('bucket',1.65,2.46)
        elif kind=='court':
            put('fountain',0,0,1.12,sink=.21,solid=True)
            put('lion',0,-4,2.71,solid=True)
        elif kind=='root':
            r.tree('glow',x,z,1.61,yaw)
            put('shrine',-4.5,-3,.71,solid=True)
        else:
            put('jets',0,0,1.13,solid=True)
        for i in (-1,1):
            put('seat',3.7*i,2.8,1.28,-52*i)
            put('ward' if kind in ('root','well') else 'lamp',i*4,-1,1.12,85*i,sink=.16)
            r.knot(*at(3*i,-3),9,('aster','orchid','rose','grasses'),2.1)
    elif kind in ('beacon','post','winch','pyre'):
        put({'beacon':'watch','post':'platform','winch':'derrick','pyre':'gap'}[kind],0,-2,
            1.22,11,solid=True,sink=.17)
        put('handcart',-4,2,1.12,-22,solid=True)
        stock(1,3,'timber')
        put('coal',-1,4,1.57)
        r.fence(at(4,-4),at(5,4),'timbers')
    elif kind=='woodcutters':
        for i in (-1,0,1):
            stock(i*3.68,-2,'timber')
            put('stump',3.1*i,3+i*1.54,1.3,i*26,sink=.5)
        put('wagon',-1,1,1.06,78,solid=True)
    elif kind=='canopy':
        put('gazebo',0,0,1.65,sink=.1,solid=(.51,.51))
        put('ward',4,4,1.24)
        r.tree('gold',*at(-4,-5),1.16)
        stock(-1,5,'produce')
    elif kind=='ruined':
        put('gap',-3,-1,1.62,11,sink=1.12,solid=True)
        put('ruin',4,2,1.13,-76,sink=.45,solid=True)
        put('sentinel',1,-1,1.7,54,sink=1.5)
        r.knot(*at(-4,3),11,('fern','shrub','lily','grasses'),3.75)
    else:
        raise ValueError(kind)
    # A few shrubs run into the adjoining stand instead of a clean circular edge.
    for u,v in [(-6,-6),(6,-7),(-9,0),(7,7)]:
        r.knot(*at(u,v),9,('fern','grasses','lily','shrub'),2.63)


def waysides(r):
    rng = Random(327105)
    roads = defaultdict(list)
    for path in r.roads:
        name = re.sub(r' [0-9]+$', '',path['name'])
        if name in ROUNDS:
            line = roads[name]
            for point in path['points']:
                if not line or line[-1]!=point[::2]:
                    line.append(point[::2])
    reserves = list(r.clearings)
    for group in r.zone['spawn_groups']:
        polygon = np.array(group['volume']['polygon'])
        reserves.append((*polygon.mean(axis=0),35))
    def free(x,z,radius,relief):
        if any(math.hypot(x-a,z-b)<d+radius for a,b,d in reserves):
            return False
        if not r.ground.mask[int(z/8),int(x/8)]:
            return False
        if np.min((r.lanes[:,0]-x)**2 + (r.lanes[:,1]-z)**2)<(radius+2)**2:
            return False
        heights = [r.ground(x+dx*radius*.67,z+dz*radius*.67)
                   for dx in (-1,0,1) for dz in (-1,0,1)]
        return min(heights)>5 and max(heights)-min(heights)<relief
    manifest = []
    for name,itinerary in ROUNDS.items():
        points = np.asarray(roads[name])
        lengths = np.cumsum([0]+[math.dist(a,b) for a,b in zip(points,points[1:])])
        def point(d):
            return tuple(np.interp(d,lengths,axis) for axis in points.T)
        sequence = itinerary.split()
        total = lengths[-1]
        for i,kind in enumerate(sequence):
            side = rng.choice((-1,1))
            delta = total/(len(sequence)+1)
            for j in range(32):
                d = delta*(i+1)+min(delta*.45,15*(j//4))*(-1)**(j//2)
                a,b = point(d)
                c,e = point(d+3)
                yaw = math.degrees(math.atan2(c-a,e-b))+side*90*(-1)**j
                x,z = shift(a,b,yaw,0,-17-3*(j%3))
                allowed = 1.2 if kind in ('inn','yard','garden','toll','traders') else 2.7
                if free(x,z,12.,allowed):
                    r.clear(x,z,13.5)
                    reserves.append((x,z,26))
                    stop(r,kind,x,z,yaw)
                    seats = [] if kind in ('ruined','ford','pyre') else [
                        [round(q,2) for q in shift(x,z,yaw,0,11.6 if kind=='garden' else 9.8)]]
                    manifest.append(dict(road=name,x=round(x,2),z=round(z,2),landmark=kind,
                        yaw=round(yaw%360,3), seats=seats, region=int(r.ground.mask[int(z//8),int(x//8)])))
                    if kind in ('inn','hunters','first-king','bronze','ruined','garden'):
                        ident = 'wayside-'+kind
                        if not any(v['name']==ident for v in r.views):
                            if kind == 'ruined':
                                r.view(ident,*shift(a,b,yaw,6,7),x,z,2.3,5.1)
                            else:
                                r.view(ident,a,b,x,z,1.8,3.2)
                    break
        # Worn shoulders, landmarks at forks and small changes of pace between sights.
        for d in np.arange(44,total-18,44):
            u,v=point(d)
            a,b=point(d+3)
            yaw=math.degrees(math.atan2(a-u,b-v))+rng.choice((-90,90))
            x,z=shift(u,v,yaw,0,-rng.uniform(5.3,7.6))
            if not free(x,z,2.6,1.47):
                continue
            kind=rng.choice(['lamp','sign','bank','bank','bank','fallen','verge','verge','verge'])
            if kind in ('lamp','sign'):
                r.put(kind,x,z,yaw,1.22,sink=.38)
                r.clear(x,z,1.8)
            if kind=='bank':
                r.put('boulder',x,z,yaw,1.24,sink=1.72,solid='rock')
            if kind=='fallen':
                r.put('log',x,z,yaw+78,1.45,sink=.19)
                r.put('stump',x+1,z-1,yaw,1.24,sink=.45)
            r.knot(x,z,9,('grasses','lily','posy','fern'),2.5)
            r.put('chips',*shift(x,z,yaw,0,2.6),yaw,1.22,sink=.19)
    return manifest
