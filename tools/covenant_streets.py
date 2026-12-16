"""Shared survey, architecture and street furniture for the Seven Roads."""
import math
from collections import Counter
from random import Random

import numpy as np

from covenant_models import KEYS

HOUSES = set('cottage loft chapel tower smith inn store lean hall archive turret dormer manor shelter '
             'hoist barn mill well boathouse bastion'.split())
TREES = set('oak beech chestnut lime plum apricot cherry apple pine birch silver glow gold mangrove'.split())


def shift(x, z, yaw, u, v):
    angle = math.radians(yaw)
    c, s = math.cos(angle), math.sin(angle)
    return x+c*u+s*v, z-s*u+c*v


def samples(line, spacing):
    for (x,z), (u,v) in zip(line,line[1:]):
        count = math.ceil(math.hypot(u-x,v-z)/spacing)
        for i in range(count):
            yield x+(u-x)*i/count, z+(v-z)*i/count
    yield tuple(line[-1])


class Streets:
    def __init__(self, zone, surface, models):
        self.ground, self.models = surface, models
        self.seed = Random(21035)
        self.x0, _, self.z0 = zone['origin']
        self.layer = dict(schema=1, assets=[], instances=[], objects=[], origin=zone['origin'],
                          terrain_identity=zone['imported_terrain']['identity'])
        self.zone = zone
        self.clearings, self.trunks, self.strokes = [], [], []
        self.entries, self.solids, self.views = [], [], []
        self.usage = Counter()
        self.slots = {}
        self.roads = [p for p in zone['paths'] if p['kind']=='road']
        self.lanes = np.array([q for p in self.roads for q in samples([v[::2] for v in p['points']],.55)])
        self.people = np.array([q['position'][::2] for q in zone['markers']])
        self.wild = False

    def view(self, name, x, z, tx, tz, eye=1.7, target=1.9):
        self.views.append(dict(name=name, eye=[x,self.ground(x,z)+eye,z],
                               target=[tx,self.ground(tx,tz)+target,tz]))

    def light(self,x,y,z,power=24500,reach=5.4):
        self.layer.setdefault('lights',[]).append([round(x-self.x0,2),round(y,2),
                                                   round(z-self.z0,2),power,reach])

    def clear(self, x, z, radius):
        self.clearings.append((x,z,radius))

    def paint(self, x, z, radius=5., surface='dirt', blend=.8):
        self.strokes.append(dict(op='paint_terrain',paint=dict(centre=[round(x,2),round(z,2)],
            radius_metres=round(max(4,min(32,radius)),2),surface=surface,blend=round(blend,2))))

    def path(self, line, radius=4., surface='dirt', blend=.8):
        for x,z in samples(line,2.4):
            self.paint(x,z,radius,surface,blend)

    def thoroughfares(self):
        for p in self.roads:
            stone = p['name'] in ('Archive steps','West ward','The Royal Avenue','Orndal forecourt')
            width = p['width_metres']
            for i,(x,z) in enumerate(samples([v[::2] for v in p['points']],2.65)):
                if 3429 < x < 3452 and 4650 < z < 4685:
                    continue
                radius = width*(.98+.07*math.cos(i*.24)) + (2.3 if stone else 0.)
                self.paint(x,z,radius,'rock' if stone else 'dirt',.88)

    def box(self, label, x, z, yaw, width, height, depth, base=None):
        y = self.ground(x,z)-.16 if base is None else base
        a = math.radians(yaw)/2
        self.layer['objects'].append(dict(kind='box',
            center=[round(x-self.x0,3), round(y+height/2,3), round(z-self.z0,3)],
            size=[round(k,3) for k in (width,height,depth)],
            rotation=[0,round(math.sin(a),7),0,round(math.cos(a),7)]))
        self.solids.append((label,x,z,yaw,width/2,depth/2,y,y+height))

    def trunk(self, label, x, z, radius, height, base=None, sparse=False):
        y = self.ground(x,z)-.3 if base is None else base
        radius = round(max(.1, round(radius*20)/20),2)
        height = max(2*radius+.5,round(height*2)/2)
        self.trunks.append([round(x-self.x0,2),round(y,2),round(z-self.z0,2),radius,height])
        if not self.wild or not sparse:
            self.solids.append((label,x,z,0,radius,radius,y,y+height))

    def put(self, name, x, z, yaw=0., scale=1., *, sink=0., solid=False, level=None, pivot=False,
            trunk_radius=None):
        """Place by plan centre, except for trunk or shared modular pivots. Heights in metres."""
        key = KEYS.get(name,name)
        item = self.models[key]
        low, high = item['bounds']
        scale, yaw = round(float(scale),3),round(float(yaw)%360,1)
        w,h,d = ((b-a)*scale for a,b in zip(low,high))
        tree = trunk_radius is not None or name in TREES or (
            self.wild and 'tree' in key.lower() and 'cluster' not in key.lower())
        if pivot or (tree and low[0]<=0<=high[0] and low[2]<=0<=high[2]):
            px,pz = x,z
        else:
            px,pz = shift(x,z,yaw,-(low[0]+high[0])*scale/2,-(low[2]+high[2])*scale/2)
        # Some eroded shorelines are narrower than a cliff's offset from its
        # source pivot. Keep both the grounded centre and the exported point on land.
        if self.wild and 'cliff' in key.lower() and not self.ground.mask[int(pz//8),int(px//8)]:
            return
        ground = self.ground(x,z)
        base = ground if level is None else level
        py = base - sink - (0 if pivot or name in HOUSES else low[1]*scale)
        slot = self.slots.setdefault(key,len(self.slots))
        if slot == len(self.layer['assets']):
            self.layer['assets'].append(key)
        record = [slot,round(px-self.x0,2),round(py,3),round(pz-self.z0,2),yaw,scale]
        if self.wild and self.usage[key]:
            self.layer['instances'].append(record)
        else:
            self.entries.append((key,record,name,solid))
        self.usage[key] += 1
        if name=='coal':
            self.light(x,py+h+.38,z,73000,5.7)
        elif name=='ward' and (int(x+z)%2==0):
            self.light(x,py+h*.65,z,27500,5.3)
        elif name=='lamp' and any(math.dist((x,z),centre)<40 for centre in [
                (1328,3632),(3440,4668),(5890,4878),(4006,2910),(1968,1932)]):
            self.light(x,py+h*.74,z,35500,6.4)
        if solid in ('trunk','timber'):
            radius = (min(.76,max(.16,h*.026)) if trunk_radius is None
                      else min(.95,max(.10,trunk_radius*scale)))
            self.trunk(name,x,z,radius,min(6.,h*.64),sparse=solid=='timber')
        elif solid=='rock':
            self.box(name,x,z,yaw,w*.61,max(.4,h*.67),d*.61,ground-.26)
        elif solid:
            a,b = solid if isinstance(solid,tuple) else (.81,.81)
            self.box(name,x,z,yaw,w*a,max(.55,py+high[1]*scale-base)*.88+.3,d*b,base-.24)
        return py + high[1]*scale

    def finish(self):
        if len(self.layer.get('lights',[]))>128:
            raise ValueError('Regional light budget exceeded')
        # Primary placements are also available to the editor's ordinary selection tools.
        primary, triangles = set(), 0
        unique = {}
        extras = []
        for i,(key,record,name,solid) in enumerate(self.entries):
            if key not in unique:
                unique[key]=i
            else:
                priority = 0 if name in HOUSES or name in ('barn','gate','watch','spire','cabin') else (
                    1 if solid else 2 if name in ('merlon','ashlar','passage','crown','gable') else 3)
                extras.append((priority,i))
        for i in list(unique.values())+[v for _,v in sorted(extras)]:
            tri = self.models[self.entries[i][0]]['triangles']
            if triangles+tri <= 1565000 and len(primary)<1536:
                primary.add(i)
                triangles += tri
        assert primary.issuperset(unique.values())
        self.zone['scenery'] = scenery = []
        for i,(key,record,name,_) in enumerate(self.entries):
            if i in primary:
                _,px,y,pz,yaw,scale = record
                scenery.append(dict(id=80000+len(scenery),name=self.models[key]['name'][:60],
                    asset=self.models[key]['id'],position=[round(px+self.x0,3),y,round(pz+self.z0,3)],
                    yaw_degrees=yaw,scale=scale))
            else:
                self.layer['instances'].append(record)
        print(len(scenery),'editor nodes,',triangles,'triangles,',len(self.layer['instances']),
              'additional copies,',len(self.layer['objects']),'bodies,',len(self.trunks),'forest stems',flush=True)

    def audit(self):
        # Ground-level clearance from the spine of every public road and contact.
        contacts, streets = [], []
        bins = {}
        for p in self.lanes:
            bins.setdefault((int(p[0]//32),int(p[1]//32)),[]).append(p)
        for label,x,z,yaw,w,d,low,high in self.solids:
            if low>self.ground(x,z)+2.2:
                continue
            c,s = math.cos(math.radians(yaw)),math.sin(math.radians(yaw))
            def margin(array):
                u,v = (array-[x,z]).T
                return np.hypot(np.maximum(0,abs(c*u-s*v)-w),np.maximum(0,abs(s*u+c*v)-d))
            if len(self.people) and min(margin(self.people)) < 1.45:
                contacts.append([label,round(x,1),round(z,1),self.people[margin(self.people).argmin()].tolist()])
            nearby = [p for i in range(int(x//32)-1,int(x//32)+2) for j in range(int(z//32)-1,int(z//32)+2)
                      for p in bins.get((i,j),())]
            if nearby:
                gaps = margin(np.asarray(nearby))
                if gaps.min()<1.15:
                    streets.append([label,round(x,1),round(z,1),nearby[gaps.argmin()].round(1).tolist()])
        return dict(contacts=contacts,roads=streets)

    def paving(self, line, breadth=1.0):
        for (x,z),(u,v) in zip(line,line[1:]):
            turn = math.degrees(math.atan2(u-x,v-z))
            count = math.ceil(math.hypot(u-x,v-z)/(5.4*breadth))
            for i in range(count):
                t = (i+.5)/count
                a,b = x+(u-x)*t, z+(v-z)*t
                self.put('cobble',a,b,turn+180*(i%2),breadth,sink=.332*breadth)
                for sign in (-1,1):
                    k = self.seed.choice(['chips','chips','setts'])
                    self.put(k,*shift(a,b,turn,sign*self.seed.uniform(1.4,2.)*breadth,
                        self.seed.uniform(-2.,2.)),turn+5*i,breadth*.82,sink=(.14 if k=='chips' else .26)*breadth)

    def fringe(self, a, b, flowers=True):
        for u,v in samples([a,b],1.4):
            self.put('grasses',u,v,self.seed.randrange(360),self.seed.uniform(.41,.83),sink=.17)
            if flowers and self.seed.random()<.64:
                self.knot(u,v,3,('posy','aster','lily'),.75)

    def house(self, name, x, z, yaw=0, scale=1.):
        """The pitched roof overhang is excluded from the structural footprint."""
        self.paint(x,z,7.8*scale,'dirt',.67)
        self.put(name,x,z,yaw,scale,sink=.07 if name in HOUSES else .14,solid=(.78,.75))
        if name=='lodge':
            self.put('gable',x,z,yaw,scale,pivot=True,sink=.14)

    def tree(self, name, x, z, scale=1., yaw=None):
        yaw = self.seed.uniform(0,360) if yaw is None else yaw
        self.put(name,x,z,yaw,scale,solid='trunk',
                 sink=scale*dict(glow=1.5,oak=.5,chestnut=.9,beech=.5,mangrove=.9).get(name,.16))

    def knot(self, x, z, n=5, palette=('posy','aster','lily','rose'), spread=1.5):
        for _ in range(n):
            a, r = self.seed.uniform(0,6.28), self.seed.uniform(.08,spread)
            self.put(self.seed.choice(palette),x+math.cos(a)*r,z+math.sin(a)*r,
                     self.seed.uniform(0,360),self.seed.uniform(.58,1.14),sink=.09)

    def planter(self,x,z):
        y = self.put('tub',x,z,20,1.04)
        for u,v,k,s in [(.05,.12,'rose',.6),(-.07,.03,'aster',.48),(.07,-.16,'lily',.68)]:
            self.put(k,x+u,z+v,65,s,level=y-.17)

    def meal(self,x,z,yaw=0):
        y = self.put('table',x,z,yaw,1.16,solid=True)
        for v in (-.89,.89):
            self.put('seat',*shift(x,z,yaw,0,v),yaw,1.1)
        for key,u,v,turn in [('bread',-.5,-.12,38),('mug',.72,.18,8),
                             ('cheese',.28,0,47),('mug',-.9,.26,-45),('lantern',.86,-.28,0)]:
            self.put(key,*shift(x,z,yaw,u,v),yaw+turn,level=y-.012)

    def stock(self,x,z,yaw=0,kind='cargo'):
        layout = {
            'cargo':[('cargo',0,0,0),('bin',1.9,.57,19),('cask',-1,.93,9),('cask',-.18,1,-14)],
            'grain':[('hay',0,0,0),('hay',1.65,0,-6),('sack',-.45,.9,10),('sack',.25,.85,45),
                     ('basket',1.1,.98,-20)],
            'timber':[('log',0,0,90),('log',-.13,.55,90),('log',.3,1.2,88),('stump',2,0,0)],
            'wine':[('cask',0,0,0),('cask',.81,0,30),('cask',.4,.73,10),('bucket',1.44,.62,11)],
            'produce':[('bin',0,0,5),('tub',.97,0,0),('basket',.55,.86,35),('basket',-.23,.86,-18)]
        }[kind]
        for i,(k,u,v,turn) in enumerate(layout):
            px,pz = shift(x,z,yaw,u,v)
            top = self.put(k,px,pz,yaw+turn,1.,sink=.04,solid=not i and k!='log')
            if k=='hay' and i==0:
                self.put('hay',*shift(x,z,yaw,.48,v),yaw+3,level=top-.07)
            if kind=='produce' and k!='bin':
                for j in range(3):
                    self.put('cabbage',*shift(px,pz,120*j,.17,0),120*j,.72,level=top-.21)

    def market(self,x,z,yaw=0,stall='stall',kind='produce'):
        self.put(stall,x,z,yaw+dict(stall=90,greengrocer=90).get(stall,0),1.13,sink=.07,solid=(.8,.74))
        self.stock(*shift(x,z,yaw,2.4,-.34),yaw,kind)
        self.planter(*shift(x,z,yaw,-1.94,1.2))
        self.paint(x,z,6.2,'dirt',.65)

    def bunting(self,x,z,yaw=0,scale=1.):
        levels = []
        for s in (-1,1):
            u,v = shift(x,z,yaw,5*s*scale,0)
            levels.append(self.put('lamp',u,v,yaw+90*s,1.38*scale,sink=.24))
        self.put('pennants',x,z,yaw,scale,level=min(levels)-.95*scale)

    def fence(self,a,b,kind='picket',height=1.):
        length = math.dist(a,b)
        yaw = math.degrees(math.atan2(a[1]-b[1],b[0]-a[0]))
        count = max(1,round(length/((4.4 if kind=='timbers' else 2.5)*height)))
        step = length/count
        scale = step/(4.42 if kind=='timbers' else 2.5)
        for i in range(count):
            x,z = shift(*a,yaw,(i+.5)*step,0)
            self.put(kind,x,z,yaw,scale,sink=.13*scale if kind!='rails' else -.29*scale)
            if kind=='rails' or kind=='picket' and i%3==0:
                self.put('post',*shift(*a,yaw,i*step,0),yaw,scale,sink=.07)
        if kind!='timbers':
            self.put('post',*b,yaw,scale,sink=.07)
        for i in range(math.ceil(length/10)):
            width=min(length-10*i,10.)
            if width<.001:
                break  # Rotation can leave a sub-millimetre remainder.
            x,z = shift(*a,yaw,10*i+width/2,0)
            wall = kind=='timbers'
            self.box(kind,x,z,yaw,width,scale*(4 if wall else 1.44),1 if wall else .21)

    def field(self,x,z,n,m,yaw=0,fruit=None):
        stride = 5.1 if fruit else 1.77
        for i in range(n):
            for j in range(m):
                u,v = shift(x,z,yaw,(i-(n-1)/2)*stride,(j-(m-1)/2)*stride)
                if fruit:
                    self.tree(fruit[(i+j//2)%len(fruit)],u,v,self.seed.uniform(.93,1.28))
                    if j%2==0:
                        self.knot(u,v,2,('aster','posy'),1.25)
                else:
                    self.put('grain',u,v,yaw+self.seed.uniform(-18,18),self.seed.uniform(.88,1.14),sink=.08)
                    if i%3==0 and j%3==0:
                        self.paint(u,v,5,'dirt',.68)
        if not fruit:
            self.put('strawman',*shift(x,z,yaw,n*.43,m*.51),yaw-25,1.15,sink=.53)
        for sign in (-1,1):
            self.fence(shift(x,z,yaw,-n*stride*.5,sign*(m*stride*.5+1.)),
                       shift(x,z,yaw,n*stride*.5,sign*(m*stride*.5+1.)),'rails')
