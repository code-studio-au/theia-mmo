"""Restore the 16 km Covenant master around the surveyed Seven Roads terrain.

North is -Z. All design coordinates are global metres once transformed here.
The old 2 m grid is translated by a whole number of samples, never stretched.
"""
import hashlib
import heapq
from io import BytesIO
import math
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from PIL import Image, ImageDraw

from covenant_ground import Ground
from covenant_library import BUILD, LOCAL, read, write
from import_heightfield import publish

ARCHIVE = Path.home()/'Desktop/Images/Heightmaps/Covenant_All_20_Zone_Heightmaps_v1.zip'
GENTLE = BUILD/'covenant-seven-gentle-v2/master-gentle-metres.npy'
CAMPAIGN = LOCAL/'seven-roads-story'
SEVEN = LOCAL/'seven-roads-r9'
FULL = LOCAL/'covenant-crowns'
CURRENT_DRAFT = 'covenant_r17'
CAPITALS = ('D3', 'K3', 'A3')
CITY_RADIUS = 228
DX, DZ = 4442, 4886
BOUNDS = [[0, 0], [16000, 16000]]
ORIGIN = [8000, 0, 8000]
ROYAL = (5890+DX, 4878+DZ)
PORT = (13144, 8512)
CODES = 'H1 H2 H3 D1 D2 D3 K1 K2 K3 A1 A2 A3 S1 S2 S3 S4 S5 S6 S7 S8'.split()
NAMES = ['Millhaven', 'Stoneford', 'Valecrown', 'Orndal', 'Karvek', 'Kar Durn',
         'First Highlands', 'Wardstone Uplands', 'Drom Kar', 'Greenward',
         'Canopy Marches', 'Sylvaren', 'Tidehold', 'Treaty Marches', 'Freightworks Basin',
         'Chainworks Scar', 'Restricted Passage Uplands', 'Delegation Reach',
         'Anchor Marches', 'Screening Wilderness']
SITES = dict(D2=(8000,6208), D3=(10864,6240), K1=(5584,2512), K2=(8320,1456),
             K3=(8208,3968), A3=(8080,14464), S3=(10144,4480), S4=(12432,5680),
             S5=(10240,3088), S6=(13184,6400), S7=(9888,11360), S8=(10800,7776))
REGISTER = (5824+DX,5056+DZ)
BURNT = (REGISTER[0]-40, REGISTER[1]+204)
ARCHIVE_SHA = '37d90ce16b527dbb8eb32800171d96c6063f88023df8099ae1862af52df7427f'
MASTER_SHA = 'd2f16986569998cdcbf05873c98adddf51912a513c79b58ba1ba9110771fde93'


def translated(xz):
    return xz[0]+DX, xz[1]+DZ


def radius(code):
    return CITY_RADIUS if code in CAPITALS else 100


def links():
    """Enter a district on a road axis. Junctions on old roads use their surveyed coordinates."""
    def gate(code, direction):
        x,z = SITES[code]
        dx,dz = dict(E=(1,0), W=(-1,0), N=(0,-1), S=(0,1))[direction]
        return x+dx*radius(code), z+dz*radius(code)

    crown_x, crown_z = ROYAL
    px,pz = PORT
    turn = (12208,8340)
    return [
        ('Embassy Highway', (crown_x+163,crown_z), turn, 8),
        ('Tidehold harbour road', turn, (px-540,pz), 9),
        ('The Screening Road', gate('S8','E'), turn, 6),
        ('North Stores post road', translated((6110,4598)), gate('S8','S'), 6),
        ('Deepward cart road', translated((1968,1892)), gate('D2','W'), 6),
        ('Treaty caravan road', translated((4006,2910)), gate('D2','S'), 6),
        ('The Anvil Road', gate('D2','E'), gate('D3','W'), 7),
        ('The Foundry Steps', gate('D3','S'), gate('S8','N'), 6),
        ('Chronicle pass', gate('D2','N'), gate('K3','S'), 6),
        ('Road of First Witness', gate('K3','W'), gate('K1','E'), 5),
        ('Heatherway', gate('K1','N'), gate('K2','W'), 5),
        ('The Wardstone Descent', gate('K2','S'), gate('K3','N'), 5),
        ('The Weigh Road', gate('K3','E'), gate('S3','W'), 6),
        ('Restricted Passage', gate('S3','N'), gate('S5','S'), 5),
        ('The Iron Spur', gate('S3','E'), gate('S4','N'), 6),
        ('Freight incline', gate('D3','N'), gate('S3','S'), 6),
        ('Chainworks convoy road', gate('D3','E'), gate('S4','W'), 6),
        ('Letters of Passage', gate('S4','E'), gate('S6','N'), 5),
        ('Anchor Road', (crown_x,crown_z+245), gate('S7','N'), 6),
        ('Pillar Road', gate('S7','W'), translated((3428,6584)), 5),
        ('The Green Stair', translated((3228,6848)), gate('A3','N'), 5),
    ]


def edge(t):
    t = np.clip(t,0,1)
    return 1 - t*t*(3-2*t)


def mask_runs(a):
    flat = a.reshape(-1)
    ends = np.r_[0, np.where(flat[1:] != flat[:-1])[0]+1, len(flat)]
    return np.column_stack((flat[ends[:-1]], np.diff(ends))).tolist()


def source(archive, gentle):
    if hashlib.sha256(archive.read_bytes()).hexdigest() != ARCHIVE_SHA:
        raise ValueError('Expected the reviewed v4 Covenant heightmap archive')
    if hashlib.sha256(gentle.read_bytes()).hexdigest() != MASTER_SHA:
        raise ValueError('Changed gentle heightfield, check the contour alignment')
    with ZipFile(archive) as zf:
        def get(key):
            return np.asarray(Image.open(BytesIO(zf.read('master/Covenant_'+key+'.png'))))
        return get('Zone_ID_Mask'), get('Land_Mask') > 0, np.load(gentle)


def resample(master):
    # At most 128 output rows of temporary float arrays. Block boundaries use
    # identical master coordinates, including the terminal sample at 16 km.
    p = np.arange(8001,dtype=np.float32)*(4096./8000)
    lo = p.astype(int)
    hi = np.minimum(lo+1,4096)
    t = (p-lo).astype(np.float32)
    out = np.empty((8001,8001),dtype='<f4')
    for start in range(0,len(out),128):
        s = slice(start,start+128)
        row = master[lo[s]]*(1-t[s,None]) + master[hi[s]]*t[s,None]
        out[s] = row[:,lo]*(1-t) + row[:,hi]*t
    return out


def survey(cost, start, end):
    """Least-cost pass with an impassable sea and a penalty for steep side slopes."""
    step = 16
    a,b = [tuple(round(x/step) for x in p) for p in (start,end)]
    moves = [(x,z,math.hypot(x,z)) for x in (-1,0,1) for z in (-1,0,1) if x or z]
    queue, parent, seen = [(0.,0.,a)], {a:None}, {a:0.}
    while queue:
        _, score, pt = heapq.heappop(queue)
        if pt == b:
            break
        if score > seen[pt]:
            continue
        for dx,dz,length in moves:
            x,z = q = pt[0]+dx,pt[1]+dz
            if not (0<x<1000 and 0<z<1000):
                continue
            new = score + length*cost[z,x]
            if new < seen.get(q,math.inf):
                parent[q], seen[q] = pt,new
                heapq.heappush(queue,(new+math.dist(q,b),new,q))
    if b not in parent:
        raise ValueError(f'No dry crossing from {start} to {end}')
    line = []
    while b:
        line.append((step*b[0],step*b[1]))
        b = parent[b]
    points = np.array(line[::-1],dtype=float)
    points[0],points[-1] = start,end
    for _ in range(8):
        points[1:-1] = (points[:-2]+2*points[1:-1]+points[2:])/4
    return points.round(2).tolist()


def window(array,x,z,rx,rz):
    x0,z0 = int((x-rx)//2),int((z-rz)//2)
    x1,z1 = int((x+rx)//2)+1,int((z+rz)//2)+1
    return array[z0:z1,x0:x1], np.arange(x0,x1)[None,:]*2-x, np.arange(z0,z1)[:,None]*2-z


def pad(array, centre, size, apron, level=None):
    x,z = centre
    rect = isinstance(size,tuple)
    w,d = size if rect else (size,size)
    view,u,v = window(array,x,z,w+apron,d+apron)
    distance = np.hypot(np.maximum(0,abs(u)-w),np.maximum(0,abs(v)-d)) if rect else np.hypot(u,v)-w
    if level is None:
        level = np.median(view[distance<=0])
    view += edge(distance/apron)*(level-view)
    return float(level)


def capital_surrounds(array, code):
    """Blend a stable public floor into the local relief, keeping the four pass mouths open."""
    x,z = SITES[code]
    view,u,v = window(array,x,z,416,416)
    distance = np.hypot(u,v)
    # Raised shoulders behind the hold, a broken highland rim west of
    # the council and a low wooded bank by Sylvaren's freight approach.
    folds = {
        'D3': [(-146,-263,72,64,65), (142,-266,54,74,61), (-275,-116,36,47,75)],
        'K3': [(-244,-169,29,66,57), (-221,176,18,63,70), (160,-238,21,57,56)],
        'A3': [(-160,-251,10,66,73), (129,-270,7,60,55), (245,123,9,72,87)],
    }
    blend = edge((distance-364)/48) * (1-edge((distance-CITY_RADIUS-3)/66))
    for a,b,height,w,d in folds[code]:
        view += blend * height * np.exp(-((u-a)/w)**2-((v-b)/d)**2)


def capital_road(cost, start, end):
    """Keep the first few cart lengths square to the gate before resuming the grade survey."""
    def mouth(point):
        for code in CAPITALS:
            x,z = SITES[code]
            u,v = point[0]-x,point[1]-z
            if abs(u)+abs(v) == CITY_RADIUS and not (u and v):
                return point[0]+44*np.sign(u), point[1]+44*np.sign(v)
        return point

    a,b = mouth(start), mouth(end)
    line = survey(cost,a,b)
    if a != start:
        line[:0] = np.linspace(start,a,3,endpoint=False).tolist()
    if b != end:
        line.extend(np.linspace(b,end,4)[1:].tolist())
    return line


def grade(ground, line, width):
    """Project each sample onto its closest road segment, including at bends."""
    points = np.asarray(line)
    lengths = np.linalg.norm(np.diff(points,axis=0),axis=1)
    y = np.array([ground(*p) for p in points])
    for _ in range(9):
        y[1:-1] = (y[:-2]+2*y[1:-1]+y[2:])/4
    # Keep both road junctions fixed while bounding longitudinal grade.
    for sign in (1,-1):
        a = y[::sign]
        lengths_here = lengths[::sign]
        remaining = lengths_here[::-1].cumsum()[::-1] - lengths_here
        for i,distance in enumerate(lengths_here[:-1]):
            a[i+1] = np.clip(a[i+1],a[i]-.26*distance,a[i]+.26*distance)
            a[i+1] = np.clip(a[i+1],a[-1]-.26*remaining[i],a[-1]+.26*remaining[i])
    reach = width/2+22
    x0,z0 = ((points.min(axis=0)-reach)//2).astype(int)
    x1,z1 = ((points.max(axis=0)+reach)//2+1).astype(int)
    view = ground.samples[z0:z1,x0:x1]
    distance = np.full_like(view,reach)
    heights = view.copy()
    for i,((a,b),(c,d)) in enumerate(zip(points,points[1:])):
        s = np.s_[int((min(b,d)-reach)//2)-z0:int((max(b,d)+reach)//2)+1-z0,
                  int((min(a,c)-reach)//2)-x0:int((max(a,c)+reach)//2)+1-x0]
        u = np.arange(s[1].start+x0,s[1].stop+x0)[None,:]*2-a
        v = np.arange(s[0].start+z0,s[0].stop+z0)[:,None]*2-b
        t = np.clip((u*(c-a)+v*(d-b))/lengths[i]**2,0,1)
        h = np.hypot(u-t*(c-a),v-t*(d-b))
        use = h < distance[s]
        distance[s][use] = h[use]
        heights[s][use] = (y[i]+t*(y[i+1]-y[i]))[use]
    view += edge((distance-width/2-3)/19)*(heights-view)


class Continent(Ground):
    def __init__(self, root):
        self.samples = np.load(root/'metres.npy',mmap_mode='r')
        self.mask = np.load(root/'regions.npy')
        self.routes = read(root/'routes.json')

    def descriptor(self, root):
        folder = (root/'heights').resolve()
        manifest = (folder/'terrain.manifest.json').read_bytes()
        identity = list(hashlib.sha256(b'theia-saved-height-terrain-v2\0'+manifest).digest())
        names = [dict(id=i,name=n) for i,n in enumerate(NAMES,1)]
        if self.mask.max() == 21:
            names.append(dict(id=21, name='Ashen Reach'))
        regions = dict(terrain_identity=identity,bounds=BOUNDS,north_positive_z=False,
                       size=[1000,1000],names=names,runs=mask_runs(self.mask[1::2,1::2]))
        high = (2,4,5,6,7,8,9,11,15,16,17)
        return dict(package=str(folder),identity=identity,bounds=BOUNDS,cells=64,
                    style=dict(biome='meadow',season='summer',grass_cover=True),
                    regions=dict(map=regions,blend_metres=64,
                                 biomes={str(k):'alpine' for k in high}))


def terrain(root, archive=ARCHIVE, gentle=GENTLE):
    masks,land,master = source(archive,gentle)
    root.mkdir(parents=True)
    g = Continent.__new__(Continent)
    g.samples = resample(master)
    lookup = np.rint((np.arange(2000)*8+4)/3.90625).astype(int)
    g.mask = masks[lookup[:,None],lookup]
    source_mask = g.mask.copy()
    before = Ground(Path(read(CAMPAIGN/'realm.zone.json')['imported_terrain']['package']))
    # R9 cropped the eastern border with a strip of repeated height samples.
    # Blend only the perimeter back into the master, keeping all surveyed towns.
    h,w = before.samples.shape
    view = g.samples[DZ//2:DZ//2+h,DX//2:DX//2+w]
    a = np.arange(w)[None,:]
    b = np.arange(h)[:,None]
    weight = edge(1-np.minimum(np.minimum(a,w-39-a),np.minimum(b,h-10-b))/16)
    view += weight*(before.samples-view)
    for code,centre in SITES.items():
        x,z = centre
        if CODES[g.mask[z//8,x//8]-1] != code or not g.mask[z//8,x//8]:
            raise ValueError('District outside zone '+code)
        pad(g.samples,centre,radius(code)+4,144)
        if code in CAPITALS:
            capital_surrounds(g.samples,code)
    x,z = ROYAL
    pad(g.samples,(x-8,z+42),(224,226),40,g(x,z))
    pad(g.samples,BURNT,36,30)
    x,z = PORT
    # Cut a sheltered quay into S1, keeping the outer headlands. The sea
    # blends back to the survey north and south of the harbour mouth.
    pad(g.samples,(x-270,z),(270,346),150,1.20)
    water,u,v = window(g.samples,x+200,z,200,520)
    water *= (1-edge((abs(v)-356)/164)*np.clip((u+200)/4,0,1))
    g.mask[(z-344)//8:(z+344)//8,(x-544)//8:x//8] = 13
    g.mask[(z-352)//8:(z+352)//8,x//8:(x+400)//8] = 0
    # The protected border includes every island. Only artificial dock works
    # may change land membership in the eastern harbour's immediate extent.
    dz,dx = np.gradient(g.samples[::8,::8].astype(float),16.)
    slope = dx*dx + dz*dz
    cost = 1+14*slope
    cost[g.samples[::8,::8]<1.] = np.inf
    cost[g.samples[::8,::8]<.1] = np.inf
    for (x,z),r in [(p,radius(k)+(32 if k in CAPITALS else 0)) for k,p in SITES.items()]+[(ROYAL,160),(BURNT,56)]:
        cost[np.hypot(np.arange(1001)[None,:]*16-x,np.arange(1001)[:,None]*16-z)<r-8] += 70
    # Avoid acquiring new roads across an old hamlet or its quest camp.
    for m in read(SEVEN/'map/overview.json')['landmarks']:
        x,z = translated(m['xz'])
        ix,iz = round(x/16),round(z/16)
        cost[iz-3:iz+4,ix-3:ix+4] += 20
    routes = []
    for name,start,end,width in links():
        line = capital_road(cost,start,end)
        grade(g,line,width)
        routes.append([name,line,width])
        print(name, round(sum(math.dist(a,b) for a,b in zip(line,line[1:]))),'m',flush=True)
    # The road joins just touch the flat pads. Preserve exact floor heights.
    for code,centre in SITES.items():
        pad(g.samples,centre,radius(code)+2,9,g(*centre))
    x,z = ROYAL
    pad(g.samples,(x-8,z+42),(222,224),10,g(x,z))
    x,z = PORT
    pad(g.samples,(x-273,z),(273,342),4,1.20)
    # Restore the surveyed sea floor around distorted old crop edges and
    # retain low beaches on land. Leave only the quay itself to the builder.
    idx = np.rint(np.arange(8001)*2/3.90625).astype(int)
    for off in range(0,8001,128):
        s = slice(off,off+128)
        wet = ~land[idx[s,None],idx]
        inside = (abs(np.arange(off,off+len(wet))[:,None]*2-z)<=500) & (abs(np.arange(8001)[None,:]*2-x)<=700)
        g.samples[s][wet & ~inside] = 0
    np.save(root/'metres.npy',g.samples)
    np.save(root/'regions.npy',g.mask)
    write(root/'routes.json',routes)
    result = publish(root/'metres.npy',root/'heights','theia.terrain.covenant-full',spacing=2)
    result.update(source_mask_changes_8m=int((source_mask!=g.mask).sum()),archive=ARCHIVE_SHA,
                  original_sample_translation=[DX,DZ],districts=SITES,port=PORT,royal=ROYAL,
                  district_radii={code:radius(code) for code in SITES})
    write(root/'survey.json',result)
    return Continent(root)
