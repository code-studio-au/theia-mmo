"""The healer's circuit in Greenward, the game road, and the truce line."""
import math

from covenant_seats import gate
from covenant_streets import shift


def arbor(r,x,z,yaw,scale):
    # The trunk, rather than the crown of the tree house, blocks movement.
    r.put('treehall',x,z,yaw,scale,sink=scale,pivot=True,level=r.ground(x,z)+scale)
    r.trunk('treehall',x,z,1.85*scale,7.7*scale)
    r.knot(x,z,18,('violet','fern','shrub','lily','grasses'),3.1*scale)
    for i in (-1,1):
        u,v = shift(x,z,yaw,4*i*scale,2*scale)
        r.put('ward',u,v,yaw-i*38,.94*scale,sink=.07)


def glade(r,x,z,radius,openings,grove,number=48):
    for i in range(number):
        angle = 360*i/number+r.seed.uniform(-3.4,3.4)
        if any(abs((angle-bearing+180)%360-180)<width for bearing,width in openings):
            continue
        u,v = shift(x,z,angle,0,r.seed.uniform(.87,1.16)*radius)
        r.tree(r.seed.choice(grove),u,v,r.seed.uniform(.91,1.71))
        r.knot(u,v,8,('fern','shrub','aster','lily','violet'),3.1)
        if i%3==0:
            r.put('rock',u+1,v-1,i*57,1.26,sink=.92,solid='rock')


def greenward(r):
    p,h,t = r.put,r.house,r.tree
    r.clear(1626,6536,85)
    r.clear(1986,6436,39)
    r.view('boughstead',1664,6536,1621,6535,2,6)
    r.view('healer',1629,6542,1615,6526,1.7,5)
    r.view('greenward',1662,6572,1624,6531,26,5)
    r.view('orchard',1998,6434,1978,6443,1.8,4)
    r.view('press',1963,6436,1991,6437,2,2.9)
    r.paint(1626,6536,15,'sand',.83)
    r.paint(1621,6522,12,'grass',.79)
    r.paving([(1626,6513),(1626,6558)],.85)
    r.paving([(1602,6536),(1654,6536)],.93)
    glade(r,1626,6536,61,[(90,15),(270,13),(0,6),(180,7)],['silver','gold','beech','oak'])
    # A road under silver boughs, with a separate west court sheltered by the healer's canopy.
    gate(r,1654,6536,90,'sunarch',1.49,3.13,.7)
    gate(r,1603,6536,-90,'sunarch',1.36,3.13,.7)
    arbor(r,1610,6522,47,1.42)
    arbor(r,1642,6554,202,1.23)
    arbor(r,1638,6502,148,1.09)
    for u,v,yaw,s in [(1598,6548,90,1.6),(1612,6555,165,1.44),(1648,6519,-40,1.2)]:
        h('cabin',u,v,yaw,s)
        r.fringe((u-6,v+5),(u+3,v+5))
    for u,v,turn,name,size in [(1616,6528,-16,'silk',1.19),(1618,6544,95,'gazebo',1.6),
                              (1636,6525,10,'spire',1.42),(1646,6544,180,'canopy',1.18),
                              (1604,6510,26,'gazebo',1.33),(1659,6555,241,'silk',1.32),
                              (1620,6566,14,'spire',1.23)]:
        p(name,u,v,turn,size,solid=(.61,.67))
        r.paint(u,v,size*6.1,'sand',.56)
    p('well',1633,6543,32,1.37,solid=True)
    p('shrine',1612,6501,21,.9,solid=True)
    p('coach',1664,6529,89,.81,solid=True)
    r.stock(1619,6531,-18,'produce')
    r.stock(1637,6544,37,'produce')
    r.stock(1643,6528,-16,'wine')
    r.stock(1668,6528,-104,'grain')
    r.market(1652,6544,170,'awning','produce')
    r.meal(1636,6530,0)
    r.meal(1610,6546,83)
    for u,v in [(1617,6532),(1633,6532),(1618,6540),(1633,6540),
                (1623,6517),(1629,6517),(1622,6551),(1630,6551),
                (1646,6531),(1647,6540),(1606,6541),(1667,6542)]:
        p('ward',u,v,42,1.14)
        r.knot(u,v,9,('violet','grasses','orchid','lily'),1.86)
    for turn in (0,180):
        for offset in [-1,1]:
            u,v = shift(1626,6536,turn,6*offset,11)
            t('gold' if offset==1 else 'silver',u,v,1.41)
            r.knot(u,v,12,('violet','fern','posy','lily','grasses'),2.65)
    r.field(1597,6569,5,4,8,['plum','apricot','cherry'])
    r.field(1657,6502,4,5,13,['apple','cherry'])
    r.field(1667,6569,6,4,-5,['plum','apricot'])
    r.field(1590,6524,4,3,5,['apple','cherry','plum'])
    for u,v in [(1641,6520),(1619,6508),(1615,6556),(1664,6549),(1638,6564),(1600,6525)]:
        t('glow',u,v,1.11)
        r.knot(u,v,11,('fern','shrub','violet','orchid'),2.7)
    for i in range(9):
        for side in (-1,1):
            u,v = 1671+i*6,6536+side*(5+.7*(i%3))
            t(('cherry','plum','apricot')[i%3],u,v,1.32)
            r.knot(u,v,4,('violet','lily','sunflower','grasses'),1.37)
            if i%3==0:
                p('ward',u-2,v,165,1.27,sink=.08)
    # The rain cart stays under the roof. The second load is spilled beside the wash tubs.
    h('shelter',1984,6425,-3,1.31)
    h('cabin',1998,6449,202,1.58)
    p('wagon',1984,6429,92,1.06,solid=True)
    p('wagon',1998,6440,123,1.08,solid=True)
    p('gazebo',1975,6446,12,1.45,solid=(.44,.44))
    p('totem',1992,6426,157,1.12,solid=True)
    for u,v,turn in [(1977,6430,-4),(1991,6442,11),(1985,6443,61),(1975,6441,7),(1993,6430,5)]:
        r.stock(u,v,turn,'produce')
        r.knot(u-1.84,v,4,('fern','violet','sunflower'),1.29)
    p('ward',1980,6431,12,1.26)
    p('ward',1994,6441,12,1.26)
    r.meal(1989,6447,-27)
    r.paint(1986,6436,13,'dirt',.74)
    r.field(1963,6421,5,4,6,['plum','apricot','cherry'])
    r.field(1960,6452,4,5,6,['apple','apricot'])
    r.field(2007,6417,5,4,7,['apricot','cherry','plum'])
    arbor(r,1989,6411,-15,.93)
    glade(r,1986,6436,35,[(270,23),(90,35),(0,24)],['beech','gold','silver'],20)


def canopy(r):
    p,h,t = r.put,r.house,r.tree
    r.clear(3228,6804,83)
    r.clear(3428,6584,39)
    r.view('ridgewatch',3204,6804,3235,6804,2,5)
    r.view('watch',3244,6836,3229,6804,13,5)
    r.view('infirmary',3229,6802,3217,6793,1.67,3)
    r.view('slate',3406,6584,3436,6584,2,4)
    glade(r,3228,6804,58,[(90,12),(270,11),(180,8),(0,7)],['silver','pine','pine','gold','oak'])
    gate(r,3194,6804,90,'vinearch',1.49,3.25,.74)
    gate(r,3279,6804,-90,'vinearch',1.23,3.25,.74)
    gate(r,3228,6776,0,'sunarch',1.37,3.13,.72)
    h('lodge',3242,6782,32,2.55)
    h('lodge',3202,6819,102,1.67)
    h('platform',3258,6793,41,1.73)
    h('platform',3201,6785,26,1.65)
    h('watch',3228,6751,2,1.78)
    h('cabin',3211,6842,-75,1.3)
    arbor(r,3216,6781,8,1.26)
    arbor(r,3253,6824,-52,1.46)
    for u,v,name,turn,s in [(3217,6794,'silk',27,1.26),(3210,6798,'canopy',19,1.29),
                            (3215,6815,'spire',74,1.36),(3241,6814,'gazebo',152,1.73),
                            (3238,6831,'silk',-86,1.25),(3268,6815,'canopy',130,1.45),
                            (3216,6831,'shrine',65,1.06),(3245,6763,'spire',-52,1.35)]:
        p(name,u,v,turn,s,solid=(.65,.6))
        r.paint(u,v,7,'dirt',.74)
    r.paint(3228,6804,14,'rock',.8)
    r.paving([(3203,6804),(3261,6804)],1.07)
    r.path([(3216,6796),(3228,6804),(3247,6796),(3258,6793)],4)
    r.path([(3202,6819),(3218,6822),(3232,6822),(3241,6814)],4)
    for u,v,yaw in [(3216,6799,34),(3241,6797,-18),(3239,6824,44),(3210,6824,38)]:
        r.meal(u,v,yaw)
        p('coal',u+2,v,13,1.35)
    for u,v,turn in [(3195,6795,-24),(3210,6810,175),(3200,6813,-118),(3234,6796,68),
                     (3250,6792,35),(3251,6810,8),(3223,6789,82),(3235,6821,16)]:
        r.stock(u,v,turn,'timber' if u%2 else 'cargo')
    p('handcart',3248,6797,33,1.14,solid=True)
    p('wagon',3265,6798,87,1.04,solid=True)
    for u,v in [(3216,6809),(3206,6794),(3245,6793),(3249,6811),(3259,6811),
                (3232,6817),(3223,6817),(3219,6770),(3233,6783),(3208,6828)]:
        t('glow' if u%2 else 'pine',u,v,1.26)
        r.knot(u,v,9,('violet','fern','hedge','orchid'),2.5)
    for u,v in [(3222,6797),(3233,6798),(3222,6810),(3234,6810),
                (3200,6809),(3250,6799),(3254,6809),(3222,6781)]:
        p('ward',u,v,46,1.18)
        r.knot(u,v,6,('lily','fern','grasses'),1.95)
    for i in range(10):
        a,b = 3182+i*10,6862+int(math.sin(i)*5)
        p('crag',a,b,i*110,1.+i%3*.27,sink=3.2,solid='rock')
        t('pine',a+6,b+2,1.9)
    # At the shelf a disused arch stands half-buried in the old road collapse.
    r.paint(3428,6584,17,'rock',.79)
    p('vinearch',3442,6583,68,1.4,sink=1.7)
    p('gap',3414,6563,11,1.72,sink=.95,solid=True)
    p('wagon',3420,6590,103,.99,solid=True)
    p('silk',3425,6574,25,1.22,solid=True)
    p('tent',3431,6575,-16,1.57,solid=True)
    p('sign',3433,6589,12,1.33,sink=.37)
    p('sign',3435,6579,123,1.1,sink=.29)
    r.meal(3428,6592,12)
    r.stock(3417,6576,42,'timber')
    for i in range(15):
        u,v = 3445+r.seed.uniform(-4,7),6584+r.seed.uniform(-14,12)
        p('boulder',u,v,113*i,r.seed.uniform(1,2.41),sink=1.61,solid='rock')
        r.knot(u,v,7,('rock','shrub','fern'),2.51)
    for u,v in [(3424,6562),(3438,6563),(3429,6604),(3442,6605),(3411,6601)]:
        t('silver',u,v,1.37)
        t('pine',u-3,v+3,1.62)
        r.knot(u,v,9,('violet','fern','shrub','lily'),4.)


def treaty(r):
    p,h,t = r.put,r.house,r.tree
    r.clear(3746,3150,77)
    r.clear(4006,2910,37)
    r.view('border',3746,3215,3746,3150,2,7)
    r.view('treaty',3747,3152,3722,3134,2,4)
    r.view('parley',3994,2910,4012,2910,2,3)
    r.view('stockade',3777,3191,3746,3145,24,3.1)
    # Two runs of timber protect a lit cart court. The side exits remain open to traffic.
    for v in (3117,3188):
        gate(r,3746,v,0 if v>3150 else 180,'gate',1.19,7.69,2.86)
        for s in (-1,1):
            r.fence((3746+s*9,v),(3746+s*39,v),'timbers',1.13)
            h('watch',3746+s*40,v,18*s,1.13)
    for s in (-1,1):
        u = 3746+s*41
        r.fence((u,3121),(u,3142),'timbers',1.13)
        r.fence((u,3158),(u,3184),'timbers',1.13)
        gate(r,u,3150,90*s,'gate',1.09,7.69,2.86)
        for v in (3130,3172):
            h('platform',u+4*s,v,39*s,1.34)
    r.paint(3746,3150,18,'rock',.75)
    r.paving([(3746,3184),(3746,3119)],1.27)
    r.paving([(3710,3150),(3784,3150)],1.05)
    for u,v,yaw,name,s in [(3728,3131,12,'hall',1.21),(3716,3167,110,'barn',1.06),
                           (3768,3168,253,'lodge',1.99),(3763,3133,-41,'smith',1.17),
                           (3734,3171,168,'shelter',1.13),(3777,3130,-86,'store',1.03)]:
        h(name,u,v,yaw,s)
    for u,v,yaw in [(3718,3143,-11),(3737,3139,28),(3754,3132,21),
                    (3779,3159,-78),(3736,3178,-18),(3756,3176,-43),(3776,3178,-76)]:
        p('canvas',u,v,yaw,1.27,solid=True)
        r.stock(u+3,v,17,'cargo' if v%2 else 'wine')
    for u,v,yaw in [(3726,3156,106),(3734,3161,81),(3772,3143,74),(3758,3163,-14)]:
        p('coach',u,v,yaw,1.1,solid=True)
    p('board',3738,3145,155,1.13,solid=True)
    p('well',3754,3142,27,1.44,solid=True)
    p('sign',3751,3155,-29,1.31,sink=.35)
    p('bell',3739,3156,47,1.14,sink=.29,solid=True)
    r.meal(3755,3139,59)
    r.meal(3729,3142,-6)
    r.stock(3764,3142,58,'timber')
    for i in range(6):
        u = 3754+1.3*i
        top = p('post',u,3156.3,0,1.07,sink=.17)
        if i!=3:
            p('lantern',u,3156.3,0,1.03,level=top)
    for i in range(14):
        v = 3125+8*i
        if abs(v-3150)<5 or abs(v-3188)<4:
            continue
        for s in (-1,1):
            u = 3746+5.2*s
            p('lamp',u,v,s*90,1.49,sink=.52)
            if i%2:
                p('coal',u+s*.82,v,3.5,1.18)
            if v>3191:
                r.knot(u,v,6,('grasses','shrub','lily'),1.72)
    for u,v in [(3717,3124),(3738,3124),(3774,3139),(3716,3177),(3767,3183),
                (3738,3166),(3757,3169),(3723,3145),(3779,3168)]:
        t('lime' if u%2 else 'birch',u,v,1.33)
        r.knot(u,v,8,('shrub','grasses','aster','lily'),2.6)
    glade(r,3746,3150,68,[(0,11),(180,10),(90,9),(270,9)],['pine','pine','birch','beech'],44)
    for u,v,s in [(3695,3131,1.44),(3703,3110,1.27),(3779,3103,1.6),
                  (3796,3121,1.15),(3808,3170,1.33),(3790,3183,.93),(3700,3189,1.53)]:
        p('shelf',u,v,u%74,s,sink=3.86,solid='rock')
    # Unfortified end of the truce road. Both delegations use a shared long table.
    r.paint(4006,2910,19,'sand',.77)
    gate(r,3987,2910,-90,'dragons',1.18,3.91,1.23)
    for i in (-1,0,1):
        p('canopy',4007+8*i,2900,-12*i,1.22,solid=True)
        p('canvas',4007+8*i,2921,180+16*i,1.36,solid=True)
        r.stock(4007+8*i,2925,60,'wine')
        r.meal(4015,2910+i*2.63,90)
    p('wagon',3994,2916,118,1.14,solid=True)
    p('coach',3991,2902,72,.95,solid=True)
    p('board',4004,2905,161,1.13,solid=True)
    for u,v in [(3998,2906),(4004,2916),(4011,2907),(4014,2916),(4019,2911)]:
        p('lamp',u,v,65,1.32,sink=.41)
        r.knot(u,v,4)
    for u,v,turn in [(4027,2911,82),(4023,2924,-46),(4018,2895,29),(3999,2891,8)]:
        p('ruin',u,v,turn,1.5,sink=.61,solid=True)
        r.knot(u,v,12,('violet','fern','shrub','grasses'),4.25)
    glade(r,4006,2910,31,[(270,19),(90,26)],['pine','oak','birch'],22)
