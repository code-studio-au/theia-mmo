"""Details of the work, trade and ceremonies interrupted at Covenant encounters."""
from math import cos, sin, radians
from random import Random

from covenant_streets import shift


def dress(scene, region, index, camp):
    """The pickets occupy the four corners. Keep a clear cut up the middle
    for the player's approach, and put each landmark behind the leader.
    """
    x,z,yaw = camp[:3]
    site = region*10 + index
    seed = scene.seed
    rng = scene.seed = Random(923 + site)

    def at(u,v):
        return shift(x,z,yaw,u,v)

    def place(key,u,v,scale=1.,rot=0,sink=.04,solid=False,**kw):
        return scene.put(key,*at(u,v),yaw+rot,scale,sink=sink,solid=solid,**kw)

    def prop(key,u,v,scale=1.,rot=0,sink=.13):
        return place(key,u,v,scale,rot,sink,True)

    def grove(key,points):
        for a,b,h in points:
            place(key,a,b,h,rng.randrange(360),.32,'trunk')

    def store(kind,u,v,angle):
        scene.stock(*at(u,v),yaw+angle,kind)

    def line(key,points,scale=1):
        for a,b in zip(points, points[1:]):
            scene.fence(at(*a),at(*b),key,scale)

    def stones(u,v,r,scale=1.):
        for i in range(9):
            theta = i*.698
            place('rock' if i%3 else 'boulder',u+cos(theta)*r,v+sin(theta)*r,
                  scale*rng.uniform(.28,.58),rng.randrange(360),.35)

    def ring(key,u,v,r,n,scale=1.):
        for i in range(n):
            a = 360*i/n
            place(key,u+r*sin(radians(a)),v+r*cos(radians(a)),scale,a,.12)

    def votives(u,v):
        top = prop('plinth',u,v,1.05)
        for dx,dz in ((-.4,.36),(.3,.1),(-.38,-.26)):
            place('lantern',u+dx,v+dz,1.,42,.02,level=top)

    def shade(u,v,turn,kind):
        prop('canopy',u,v,1.21,turn)
        store(kind,u+.6,v+2.6,turn+14)

    def rail(u,v,length):
        for i in range(length):
            place('track',u,v-3*i,1.,0,.045)
        prop('orecart',u,v-1,1.06,0,.01)

    def flowers(u,v,keys):
        scene.knot(*at(u,v),15,keys,2.5)

    if site == 10:  # Crowsack Yard. Grain, decoys and the stolen cart train.
        prop('mill',10,-15,.72,-20)
        line('timbers',[(-23,-14),(-24,-3),(-22,4)])
        grove('lime',[(-12,-24,1.1),(18,14,1.4),(-24,11,.9)])
        prop('handcart',-5,1,1.35,31)
        for i in range(4):
            store('grain',-14+i*2.54,-13,rng.randint(-12,13))
        for i in range(16):
            a = -3.6+sin(i*.46)*.9
            place('straw',a,i*1.2-3,.53+i*.018,rng.randrange(180),.09)
            if i%4==1:
                place('sack',a-.75,i*1.2-3,1.02,13*i)
        for u,v in ((6,4),(13,-11),(-16,17)):
            place('strawman',u,v,1.2,10*u)
            flowers(u,v,('sunflower','grasses','lily'))
    elif site == 11:  # The Briar Pens
        line('rails',[(-16,-13),(-14,-18),(-7,-19)])
        line('picket',[(6,-19),(14,-17),(18,-11)])
        line('rails',[(18,9),(16,15),(14,18)])
        prop('shelter',-11,-24,.78,24)
        prop('wreck',4,2,1.27,-37)
        for u,v in ((-14,-16),(8,-16),(16,14),(-18,2)):
            place('hay',u,v,1.45,u*4)
            flowers(u,v,('hedge','rose','shrub'))
        grove('beech',[(11,-25,1.3),(25,-10,.75),(-4,-27,.94)])
    elif site == 12:  # Bluewick Apiary
        prop('cottage',10,-24,1.12,-25)
        prop('well',-5,3,1.18,36)
        grove('apricot',[(-11,-15,1.5),(-17,7,1.74),(13,17,1.5)])
        for sign in (-1,1):
            for j in range(4):
                u,v=sign*(4.3+j*2.4),-13.2-abs(j-1)
                place('cask',u,v,1.3,j*32)
                flowers(u,v+1.4,('violet','aster','lily','sunflower'))
        shade(-14,3,35,'produce')
    elif site == 20:  # The False Customs
        prop('boathouse',5,-21,1.2,-9)
        prop('watch',-16,-20,1.17,19)
        grove('birch',[(12,-25,1.45),(-24,-13,2.5)])
        prop('skiff',-5,1,1.46,-43)
        prop('board',5,4,1.35,-26)
        scene.meal(*at(6,-12),yaw-29)
        store('cargo',-5,-13,12)
        shade(15,4,-45,'wine')
    elif site == 21:  # Split Axle
        prop('smith',12,-14,.74,-27)
        prop('coach',-5,1,1.16,-58)
        prop('wreck',5,4,1.2,51)
        prop('watch',-14,-17,.77,28)
        line('rails',[(-22,4),(-22,14),(-14,19)])
        for u in (-6,6):
            place('sign',u,21,1.2,18*u)
            store('timber',u*2,-12,-15)
    elif site == 22:  # Greyfall East Cut
        for i in range(5):
            prop('crag',-10+i*5,-28-abs(i-2),.82+.28*abs(i-2),i*47,3.)
        line('timbers',[(-18,-16),(-6,-15)])
        rail(5,6,6)
        prop('well',-4,1,1.5,48)
        store('cargo',-17,7,24)
        prop('scree',-5,-14,2.,32,.25)
    elif site == 30:  # The Burnt Register
        prop('chapel',-2,-24,1.15,-9)
        prop('bell',10,-15,1.16,9)
        prop('board',-5,4,1.38,38)
        scene.meal(*at(5,0),yaw-36)
        for i in range(4):
            prop('ruin',-10-3.1*i,-14,.64,i*81,.5)
        for u in (-16,16):
            place('sentinel',u,12,1.6,-3*u,.49)
            place('chips',u,12,1.75,14,.1)
    elif site == 31:  # Gilded Toll
        prop('sunarch',0,-21,1.84,0)
        ring('lion',0,-17,4,6,1.3)
        for u in (-5,5):
            votives(u,1)
            prop('lion',u,18,2.1,-u*7)
            place('chips',u,18,1.48,u*5,.11)
        shade(15,-14,-35,'wine')
        prop('coach',-16,8,1.07,37)
        grove('gold',[(-23,9,1.1),(21,-14,1.3)])
    elif site == 32:  # Night Oven Hollow
        prop('smith',1,-22,.97,0)
        for u,v in ((-16,-14),(-6,2),(16,14),(12,-16)):
            place('dark-fantasy/SM_Env_Cliff_Basalt_01',u,v,.52,17*u,1.75,'rock')
            stones(u,v,2.8,.85)
        store('grain',6,1,42)
        prop('handcart',15,3,1.37,-36)
    elif site == 40:  # Slagpicker Row
        prop('derrick',10,-15,1.1,-45)
        rail(-5,6,5)
        rail(5,2,4)
        for i in range(4):
            place('scree',17+i,-4+3.8*i,1.7,46*i,.32)
        line('timbers',[(-20,-14),(-21,-2),(-24,4)])
        place('bell',16,13,1.2,-40)
    elif site == 41:  # Cold Shift
        prop('bell',6,-15,1.85,-28)
        prop('watch',-13,-15,.89,22)
        line('timbers',[(16,-18),(20,-13),(22,-2)])
        scene.meal(*at(-4,1),yaw+35)
        store('wine',-6,4,86)
        grove('pine',[(23,8,1.5),(-24,-5,1.6),(13,-25,1.22)])
        for u in (4.5,6,7.5):
            place('lamp',u,4,1.68,-52)
    elif site == 42:  # Vein of Embers
        prop('crag',0,-25,1.83,19,4)
        for u,v in ((-6,-15),(7,-14),(0,-17),(-6,2),(15,4)):
            place('dungeon-realms/SM_Env_Crystals_Cluster_Large_01',u,v,
                  .71 if v>0 else 1.23,u*12,1.4,'rock')
            stones(u,v,2.6,.86)
        rail(5,4,5)
        prop('collapse',-16,17,1.54,50)
    elif site == 100:  # Silkpress
        prop('mill',11,-23,1.08,-48)
        prop('cart',5,1,1.2,61)
        for side in (-1,1):
            grove('apple',[(side*(5+i*3.5),-12.7,1.4+i*.17) for i in range(4)])
            store('produce',side*5,5,side*32)
            place('laundry',side*7,19,1.38,-12*side)
        grove('cherry',[(-11,-22,2.3),(-16,6,2.0)])
    elif site == 101:  # The Root Parliament
        grove('glow',[(-9,-26,1.7),(10,-26,1.46),(27,-7,1.43)])
        grove('gold',[(0,-16,1.5),(-5,3,.75),(16,3,1.2)])
        ring('plinth',0,-17,4.5,8,.86)
        prop('elder',6,1,1.22,-33)
        ring('morels',6,1,2,9,1.15)
    elif site == 102:  # The Still Garden
        prop('gazebo',0,-15,1.57,-8)
        prop('fountain',-6,2,.89,36)
        grove('silver',[(-14,-23,1.25),(13,-25,1.5),(16,18,1.32)])
        for u,v in ((-13,-14),(15,-14),(6,2),(5,18)):
            place('tub',u,v,1.18,24)
            ring('bucket',u,v,1.22,5,1.)
            flowers(u+1,v,('orchid','violet','posy','fern'))
    elif site == 110:  # The Empty Kennels
        prop('lodge',-10,-22,1.3,13)
        prop('watch',11,-22,.9,-43)
        prop('coop',4,2,1.4,31)
        line('picket',[(-16,-12),(-14,-17),(-9,-17)])
        line('rails',[(6,-13),(16,-12),(19,-6)])
        prop('handcart',-5,2,1.25,-19)
        grove('pine',[(2,-26,2.),(-6,-26,1.6),(23,8,1.4)])
    elif site == 111:  # Bitterleaf Lodge
        prop('treehall',1,-25,.87,-10)
        prop('dragons',0,-14,1.06)
        grove('silver',[(-16,10,1.03),(16,-15,1.48),(-20,-10,1.26)])
        for u in (-5,5):
            scene.meal(*at(u,1.5),yaw+u*10)
            place('hitch',u,19,1.47,u*17)
    elif site == 112:  # The Broken Perch
        prop('spire',-10,-22,1.64,43)
        prop('gap',10,-23,1.13,-56,1.6)
        prop('ruin',6,1,.88,92,.9)
        stones(0,-15,4,1.64)
        ring('straw',0,-15,2.8,9,1.25)
        place('straw',0,-15,2.,13,.08)
        for u in (-6,6):
            place('ruin',u,19,.88,-15*u,.88,True)
    elif site == 140:  # The Unlit Gate
        for u in (-11,11):
            prop('stonekeep',u,-22,2.,-3*u)
            line('timbers',[(u*1.3,-19),(u*1.8,-13),(u*1.94,-5)])
            for j in range(4):
                place('lamp',u*.42+j*.55,3,1.25,17*j)
                place('lantern',u*.42+j*.55,4,1.65,17*j)
        prop('coach',5,-13,1.2,-21)
        prop('board',-5,-13,1.2,21)
    elif site == 141:  # Flagless Court
        prop('dragons',3,-22,1.7,7)
        prop('gazebo',-12,-16,1.38,26)
        for u in (-6,6):
            prop('silk',u,1.5,1.12,-7*u)
            store('wine',u,5,13*u)
            prop('totem',u,16,1.45,0)
        prop('flotsam',0,-15,1.34,-76)
    elif site == 142:  # Oathbreak Rise
        prop('spire',1,-24,1.81,34)
        place('rosette',0,-14,.93,45,.23)
        for u in (-6,6):
            prop('sentinel',u,2,1.83,-5*u,.45)
            votives(u,18)
            stones(u,2,2.1,.86)
            prop('regent',u*2,-14,1.38,-3*u,.65)
    else:
        raise ValueError(f'No story dressing for site {site}')

    # Soften the bare pad on the sentry flanks. Low debris and broken
    # stone mark use without placing tall props on top of enemy homes.
    for side in (-1,1):
        for n in range(12):
            a,b = side*rng.uniform(13,23),rng.uniform(-15,22)
            scene.knot(*at(a,b),6,('grasses','fern','morels') if region in (10,11) else
                       ('grasses','chips','fern'),2.35)
        for n in range(9):
            a,b = side*rng.uniform(3.6,12),rng.uniform(-8,16)
            place('chips' if region not in (10,11) else 'morels',a,b,rng.uniform(.48,1.05),
                  rng.randrange(360),.085)
    scene.seed = seed
