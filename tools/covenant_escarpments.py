"""Dress the steep, unwalkable cuts of the twenty Covenant regions.

The survey uses the same global metres and 8 m zone ownership as the woodland
pass. Each formation has a face and a lower or lateral support planted into
the *actual* slope. All pieces are visual instances of already staged assets.
"""

from collections import Counter
from math import atan2, ceil, degrees, hypot
from random import Random

import numpy as np
from PIL import Image, ImageDraw

from covenant_continent import CODES
from covenant_habitats import districts
from covenant_streets import shift
from covenant_wilds import ALPINE, BASALT, ELVEN, GREY_CRAGS, GREY_SCREE, OCHRE_CRAGS, PINK


LIMIT = 47_000
SPIRE, TOR, SLAB = GREY_CRAGS
COLUMNS, DARK = BASALT
GRANITE, SPLIT = ALPINE
BOUGH, VEIN = ELVEN
SUN, RED, GOLD = OCHRE_CRAGS
PILE = 'nature.rock-pile-04'

# Principal outcrops, shoulders, loose stone. Broad beds interrupt the tall
# faces. A repeated entry favours an especially characteristic silhouette.
STRATA = {
    'H1': ((SUN, GOLD, TOR), (RED, SUN), (GOLD, PILE)),
    'H2': ((TOR, SPLIT, SPIRE), (SLAB, GRANITE), GREY_SCREE),
    'H3': ((GOLD, SPIRE, TOR), (SPLIT, RED), (PILE, SLAB)),
    'D1': ((COLUMNS, SPIRE, COLUMNS), (DARK, TOR), (SLAB, *GREY_SCREE)),
    'D2': ((SPIRE, TOR, SPLIT), (GRANITE, TOR), GREY_SCREE),
    'D3': ((COLUMNS, DARK, COLUMNS), (DARK, SPIRE), (DARK, SLAB)),
    'K1': ((TOR, GRANITE, SPIRE), (GRANITE, SLAB), (PILE, SLAB)),
    'K2': ((SPIRE, SPLIT, SPIRE), (GRANITE, TOR), GREY_SCREE),
    'K3': ((DARK, COLUMNS, SPIRE), (TOR, DARK), (SLAB, PILE)),
    'A1': ((BOUGH, VEIN, BOUGH), (PINK, VEIN), (PILE, VEIN)),
    'A2': ((VEIN, TOR, BOUGH), (SLAB, BOUGH), (SUN, PILE)),
    'A3': ((BOUGH, BOUGH, VEIN), (VEIN, PINK), (VEIN, PILE)),
    'S1': ((TOR, SPLIT, GRANITE), (SPLIT, SLAB), (PILE, SLAB)),
    'S2': ((RED, TOR, GOLD), (SLAB, RED), GREY_SCREE),
    'S3': ((SPIRE, GRANITE, DARK), (TOR, SLAB), GREY_SCREE),
    'S4': ((COLUMNS, COLUMNS, DARK), (DARK, SPLIT), (DARK, SLAB)),
    'S5': ((SPIRE, COLUMNS, TOR), (GRANITE, TOR), GREY_SCREE),
    'S6': ((GRANITE, TOR, GOLD), (SPLIT, SUN), (SLAB, PILE)),
    'S7': ((TOR, VEIN, SPIRE), (VEIN, SLAB), (SUN, PILE)),
    'S8': ((BOUGH, VEIN, GOLD), (PINK, VEIN), (PILE, RED)),
}


def _protected(r, field):
    """Mark public and gameplay space on the existing four-metre planning grid."""
    image = Image.new('L', (4000,4000))
    pen = ImageDraw.Draw(image)
    districts(pen, 10)

    def reserve(x,z,radius):
        pen.ellipse(((x-radius)/4,(z-radius)/4,(x+radius)/4,(z+radius)/4), 1)

    def rectangle(x,z,u,v,extra):
        pen.rectangle(((x-extra)/4,(z-extra)/4,(u+extra)/4,(v+extra)/4), 1)

    for path in r.zone['paths']:
        pts = [(x/4,z/4) for x,_,z in path['points']]
        width = 1.1*path['width_metres']+6
        pen.line(pts, 1, ceil(width/2), joint='curve')
        for x,z in (pts[0],pts[-1]):
            reserve(x*4,z*4,width)
    reserve(*r.zone['spawn'][::2], 25)
    for marker in r.zone['markers']:
        reserve(*marker['position'][::2], marker.get('radius_metres',1)+8)
    for area in r.zone['quest_areas']:
        rectangle(*area['min'][::2], *area['max'][::2], 6)
    for group in r.zone['spawn_groups']:
        xs,zs = zip(*group['volume']['polygon'])
        rectangle(min(xs),min(zs),max(xs),max(zs),6)
    for obj in r.layer['objects']:
        x,_,z = obj['center']
        reserve(x+r.x0,z+r.z0,hypot(*obj['size'][::2])*.5+6)

    # The field survey runs first. Protect the approach to every proposed
    # wildlife or enemy home, including rows that later fail admission.
    for _,x,_,z in field:
        reserve(x,z,8)
    return np.asarray(image)


def _candidates(ground):
    """Jitter the contour survey, favouring sustained faces over isolated peaks."""
    h = ground.samples[2::4,2::4]
    dz,dx = np.gradient(h,8.)
    slope = np.hypot(dx,dz)
    j,i = np.nonzero((ground.mask!=0) & (h>8) & (slope>.74))
    rng = np.random.default_rng(632487)
    rise = slope[j,i]
    # Very steep surfaces have considerably more visible area per map cell.
    # Larger formations account for part of this, then raise the density.
    chance = np.interp(rise, [.74,1.,1.5,2.,3.,5.,10.], [.025,.045,.10,.21,.35,.52,.70])
    # The Treaty and Screening ridges are gentler. Their steepest cuts
    # otherwise receive almost no dressing at the alpine density threshold.
    low = np.isin(ground.mask[j,i], [CODES.index(c)+1 for c in ('S2','S8')])
    chance[low] *= 3.1
    # Broad, uneven bands let adjacent formations read as one continuous bed.
    strata = .91+.26*np.sin(h[j,i]*.076+i*.112)+.19*np.cos(j*.17-i*.051)
    chosen = np.flatnonzero(rng.random(len(j)) < chance*strata)
    rng.shuffle(chosen)
    for n in chosen:
        a,b = i[n],j[n]
        yield int(a)*8+4,int(b)*8+4,float(rise[n]),float(dx[b,a]/rise[n]),float(dz[b,a]/rise[n])


def scatter(r, field):
    """Append deterministic visual-only formations and return their regional counts."""
    g = r.ground
    blocked = _protected(r, field)
    rng = Random(827392)
    totals = {code: Counter() for code in CODES}
    used = 0

    def put(key,x,z,yaw,height,burial,kind):
        nonlocal used
        if used >= LIMIT or not (0<x<16000 and 0<z<16000):
            return
        region = int(g.mask[int(z//8),int(x//8)])
        if not region or g(x,z)<4:
            return
        # Shelves can reach past the edge of a slope. Reject any secondary
        # that landed on a walkable bench at its foot or on the plateau.
        i,j = round(x/2),round(z/2)
        if (kind!='face' and (i<2 or j<2 or i>7998 or j>7998 or
                hypot(g.samples[j,i+2]-g.samples[j,i-2],g.samples[j+2,i]-g.samples[j-2,i])<5.6)):
            return
        lo,hi = r.models[key]['bounds']
        w,h,d = (b-a for a,b in zip(lo,hi))
        scale = round(min(height/h,46/max(w,d)),3)
        span = hypot(w,d)*scale/2+1
        if min(x,z,16000-x,16000-z) <= span:
            return
        if blocked[int((z-span)/4):int((z+span)/4)+1,
                   int((x-span)/4):int((x+span)/4)+1].any():
            return
        # A Synty pivot may be several metres off the footprint centre.
        # Check both coordinates, including centimetre rounding on export.
        px,pz = shift(x,z,round(yaw%360,1),-(lo[0]+hi[0])*scale/2,-(lo[2]+hi[2])*scale/2)
        px,pz = round(px,2),round(pz,2)
        if not g.mask[int(pz//8),int(px//8)] or g(px,pz)<1.5:
            return
        r.put(key,x,z,yaw,scale,sink=h*scale*burial)
        used += 1
        totals[CODES[region-1]][kind] += 1
        return w*scale,h*scale,d*scale

    previous = r.wild
    r.wild = True
    try:
        for x,z,slope,dx,dz in _candidates(g):
            if used >= LIMIT:
                break
            code = CODES[int(g.mask[z//8,x//8])-1]
            faces,shoulders,stones = STRATA[code]
            # Local X runs along the contour. On fractured rock, vary the
            # direction of the fault without turning it across the slope.
            angle = degrees(atan2(dx,dz))+rng.uniform(-14,14)
            x,z = x+rng.uniform(-3,3),z+rng.uniform(-3,3)
            height = min(63,10+slope*10)*rng.uniform(.78,1.23)
            key = rng.choice(faces)
            # Narrow spires rise clear of the water on the tallest cuts.
            if slope>3 and key in (GRANITE,SPLIT,SUN,RED,GOLD):
                key = SPIRE
            dims = put(key,x,z,angle,height,rng.uniform(.44,.60),'face')
            if not dims:
                continue
            w,h,d = dims
            # A broken adjoining shelf sits lower and intersects the parent
            # face. Drop down the gradient a shorter distance on steeper cuts.
            side = rng.choice((-1,1))
            across = side*w*rng.uniform(.22,.55)
            drop = min(.62*d,h*rng.uniform(.26,.55)/slope)
            a,b = x+dz*across-dx*drop,z-dx*across-dz*drop
            put(rng.choice(shoulders),a,b,angle+rng.uniform(-29,29),
                h*rng.uniform(.48,.83),rng.uniform(.45,.60),'shelf')
            if rng.random()<.48:
                across = -side*w*rng.uniform(.12,.5)
                drop = min(.84*d,h*rng.uniform(.48,.78)/slope)
                put(rng.choice(stones),x+dz*across-dx*drop,z-dx*across-dz*drop,
                    rng.randrange(360),h*rng.uniform(.18,.38),.48,'apron')
    finally:
        r.wild = previous
    return dict(instances=used,zones={code:dict(row) for code,row in totals.items()})
