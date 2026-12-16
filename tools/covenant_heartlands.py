"""Millhaven's common, fields and wash ponds. Stoneford quays and Greyfall."""
import math


def millhaven(r):
    p,t,h,k = r.put,r.tree,r.house,r.knot
    r.clear(1320,3648,113)
    r.clear(1240,3635,59)
    r.clear(1266,3737,52)
    r.clear(1413,3568,36)
    r.clear(1410,3688,41)
    r.view('millhaven',1328,3632,1328,3615,1.65,2.4)
    r.view('green',1328,3639,1328,3624,5,1)
    r.view('market',1329,3631,1317,3625)
    r.view('village',1370,3692,1314,3622,47,1)
    r.view('mill',1344,3669,1340,3693,2,6)
    r.view('granary',1290,3672,1274,3662)
    r.view('pond',1204,3649,1177,3664,3.4,2)
    r.view('ancient',1398,3576,1414,3558,2,7)
    r.paving([(1328,3597),(1328,3647)],1.16)
    r.paving([(1280,3636),(1312,3630),(1325,3631)])
    for a,b in [((1324,3600),(1324,3607)),((1333,3606),(1333,3613)),
                ((1315,3604),(1323,3606)),((1324,3615),(1324,3626)),
                ((1332,3617),(1332,3625)),((1336,3638),(1345,3642)),
                ((1313,3635),(1322,3637)),((1320,3655),(1311,3654)),
                ((1286,3639),(1270,3640)),((1267,3656),(1267,3668)),
                ((1330,3670),(1330,3680)),((1336,3687),(1347,3685))]:
        r.fringe(a,b)
    for x,z in [(1271,3668),(1277,3665),(1281,3667),(1343,3685),(1351,3696),(1319,3617)]:
        p('straw',x,z,x%67,1.4,sink=.23)
    for x,z in [(1264,3658),(1270,3652),(1350,3702),(1419,3700),(1375,3729)]:
        p('thatch',x,z,-x%120,1.18,sink=.2,solid=True)
    # Watch at the bend is the first landmark from the green.
    h('watch',1331,3554,28,1.56)
    h('cottage',1342,3550,6,1.09)
    for x,z,scale in [(1327,3573,1.2),(1318,3545,1.4),(1340,3561,1.3),
                      (1324,3541,1.3),(1301,3542,1.5),(1280,3542,1.6),(1313,3533,1.4)]:
        t('oak',x,z,scale)
        k(x,z,10,('shrub','posy','grasses'),5)
    # The green is open in four directions. Brenna has the fruit stall, Mara the forge.
    for x,z,radius in [(1327,3628,13),(1318,3626,9),(1336,3630,8),
                       (1321,3647,8),(1311,3607,7),(1348,3593,6)]:
        r.paint(x,z,radius,'dirt',.76)
    r.bunting(1328.2,3627.3)
    r.bunting(1328.2,3616.5,0,1.12)
    r.bunting(1303,3631.6,78,1.12)
    r.market(1336.1,3624.4,-96,'greengrocer')
    r.market(1317,3621.6,-4,'stall','wine')
    r.market(1321,3616,98,'awning','grain')
    r.market(1336,3615.5,-85,'stall','produce')
    r.planter(1323.6,3627.9)
    r.planter(1332.6,3628)
    r.stock(1324.35,3624,87,"produce")
    p('sign',1332.3,3626.9,18,1.15,sink=.34)
    p('board',1321,3626,168,1.1,solid=True)
    r.stock(1334.4,3627.3,12,'grain')
    p('handcart',1311,3625,-108,1.13,solid=True)
    r.meal(1336,3620,90)
    r.meal(1341,3625,3)
    p('hitch',1338,3633,101,1.1,sink=.4)
    p('lamp',1322,3636,30,1.35,sink=.29)
    p('bucket',1321.5,3648,21)
    p('well',1320.8,3649.6,15,1.56,solid=True)
    p('bell',1317.5,3648.7,-15,1.12,sink=.4,solid=True)
    k(1317,3650.2)
    r.tree('oak',1314,3643,1.04,82)
    r.meal(1319,3641,15)
    r.stock(1306,3636,87,'wine')
    k(1314,3642.6,10,spread=2.4)
    p('seat',1313,3639,170,1.2)
    p('seat',1317,3644,-87,1.2)
    r.fence((1310,3645),(1308.5,3652))
    r.fence((1313,3654),(1320.5,3656))
    r.fence((1335,3610),(1344,3611),'rails')
    r.fence((1316,3604),(1323,3605),'rails')
    # Dwellings address the lane. Different scales, setbacks and light gaps break the roofline.
    for row in [('inn',1304,3619,1,1.05),('smith',1307,3599,6,1),
                ('loft',1293,3624,19,1.18),('cottage',1284,3625,22,1.05),
                ('dormer',1285,3598,-8,1.18),('lean',1318,3596,-7,1.22),
                ('chapel',1338.6,3603,-10,1.26),('turret',1345,3618,-92,1.05),
                ('store',1350,3604,-51,.95),('loft',1340,3648,-6,1.18),
                ('cottage',1303,3647,164,1.14),('store',1316,3666,102,1.16),
                ('shelter',1296,3669,119,1),('lean',1337,3581,22,1.1),
                ('cabin',1264,3626,194,1.18),('barn',1274,3659,-3,1),
                ('cottage',1243,3646,109,1.28),('cabin',1241,3665,101,1.32),
                ('cabin',1302,3735,-40,1.1),('mill',1341,3694,156,1.12),
                ('shelter',1352,3698,23,1.03),('barn',1408,3698,-25,.92),
                ('cottage',1397,3689,-18,1.02),('cabin',1414,3665,185,1.13)]:
        h(*row)
    r.stock(1297,3627,9,'wine')
    r.stock(1313,3604,-7,'cargo')
    r.stock(1292,3604,34,'timber')
    r.stock(1270,3664,1,'grain')
    r.stock(1279,3664,-1,'grain')
    r.stock(1273,3663.7,-3,'cargo')
    p('cart',1279.6,3670,18,.9,solid=True)
    p('wreck',1241,3626,119,1.2,solid=True)
    r.stock(1245,3626,27,'cargo')
    p('bin',1238.6,3625,-22)
    p('sack',1238,3627,81)
    r.paint(1242,3628,8)
    r.path([(1242,3631),(1256,3638)])
    r.path([(1277,3670),(1285,3670)])
    p('board',1270,3669,193,1.08,solid=True)
    p('cart',1355,3691,21,1.14,solid=True)
    r.stock(1342,3685,111,'grain')
    r.stock(1401,3695,83,'grain')
    r.stock(1336,3653,54,'timber')
    for x,z,yaw in [(1294,3614,-43),(1316,3674,11),(1345,3655,0),(1244,3654,75)]:
        p('laundry',x,z,yaw,sink=.1)
        p('linen',x,z,yaw,sink=-.46)
    # Fields have separate cattle gaps, kitchen gardens and a working edge along the walk.
    r.field(1359,3671,8,6,-30)
    r.field(1370,3713,14,10,12)
    r.field(1406,3720,17,11,4)
    r.field(1321,3720,9,10,-3)
    r.field(1310,3687,3,3,2,['cherry','apple'])
    r.field(1285,3580,4,3,-3,['plum','apricot'])
    r.field(1227,3707,3,6,0,['apple','plum'])
    r.field(1386,3609,13,11,9)
    r.field(1265,3751,9,10,-10)
    r.field(1369,3570,9,4,12)
    r.field(1221,3615,5,4,5,['apricot','cherry'])
    for x,z in [(1302,3659),(1430,3670),(1272,3681)]:
        p('coop',x,z,80,1.06,sink=.23,solid=True)
        for i in range(4):
            for j in range(6):
                p('cabbage',x+i*.8-1.3,z-6+j*.78,i*10+j*35,1.45,sink=.08)
        r.paint(x,z-4,6)
    r.fence((1291,3629),(1283,3631))
    r.fence((1344,3643),(1351,3648))
    r.fence((1339,3667),(1331,3664))
    r.fence((1332,3670),(1332,3678),'rails')
    r.fence((1292,3685),(1302,3688),'rails')
    r.fence((1340,3589),(1347,3586),'rails')
    r.fence((1269,3641),(1286,3640),'rails')
    # The world opens into groves at the edges of the working land.
    for x,z in [(1321,3622),(1334,3610),(1335,3638),(1320,3602),(1310,3614),
                (1296,3644),(1280,3619),(1322,3657),(1346,3670),
                (1293,3665),(1307,3654),(1346,3628),(1352,3607),(1272,3631),
                (1251,3640),(1293,3682),(1241,3636),(1335,3698),(1379,3701)]:
        k(x,z,7,spread=1.9)
    for name,x,z,s in [('beech',1337,3637,1.02),('lime',1311,3626,1.08),
                       ('lime',1333,3611,1.05),('chestnut',1320,3590,1.19),
                       ('lime',1323,3600,1.24),('oak',1294,3592,.93),('birch',1293,3615,1.5),
                       ('lime',1338,3656,1.2),('beech',1303,3680,.96),('oak',1284,3646,.92),
                       ('oak',1247,3684,1.15),('chestnut',1250,3616,1.05),('oak',1213,3674,1.08),
                       ('birch',1268,3677,1.57),('birch',1264,3678,1.21),('beech',1337,3711,1.07),
                       ('oak',1388,3679,1),('oak',1421,3686,.84),('birch',1348,3580,1.45),
                       ('beech',1378,3644,1.17),('chestnut',1427,3657,.83),('oak',1415,3559,2.1)]:
        t(name,x,z,s)
        k(x,z,6,('shrub','fern','lily','posy'),2.5)
    for x,z in [(1260,3571),(1303,3562),(1210,3598),(1390,3633),(1355,3556),
                (1370,3597),(1439,3559),(1396,3545),(1401,3566),(1431,3581),
                (1296,3705),(1236,3726),(1304,3770),(1324,3744),(1442,3713)]:
        for i in range(4):
            u,v = x+r.seed.uniform(-4,4),z+r.seed.uniform(-4,4)
            t(r.seed.choice(('birch','lime','beech')),u,v,r.seed.uniform(.8,1.3))
            k(u,v,5,('shrub','lily','fern'),2.)
    p('stump',1408,3563,14,1.55,sink=.46)
    p('log',1419,3566,115,1.45,sink=.16)
    # The flat surface disappears into the graded banks. Docks sit on the shallow side.
    for x,z,radius,scale in [(1176,3664,32,16),(1465,3629,24,12)]:
        r.clear(x,z,radius+18)
        r.paint(x,z,32,'sand',.85)
        p('stream',x,z,0,scale,level=43.94)
        for i in range(62):
            a = i*.39
            dx,dz = math.sin(a),math.cos(a)
            distance = next((d for d in range(8,42) if r.ground(x+dx*d,z+dz*d)>43.87),40)
            if dx>.82 or distance>=40:
                continue
            u,v = x+dx*distance,z+dz*distance
            if i%4==1:
                p('lotus' if i%3 else 'pads',u-2.3*dx,v-2.3*dz,i*130,1.16,level=43.944)
            if i%6==2:
                p('rock',u,v,i*30,.85,sink=.6,solid='rock')
            elif i%9==1:
                t('mangrove',u,v,1.04)
            else:
                for j in range(3):
                    p(['reed','rush'][j%2],u+r.seed.uniform(-1,1),v+r.seed.uniform(-1,1),
                      33*i+58*j,r.seed.uniform(.34,.64),sink=.38)
    h('boathouse',1208,3664,90,1.03)
    p('jetty',1198,3668,93,1.14,level=44.12)
    r.box('jetty',1198,3668,93,6.5,1.35,11.6,43.17)
    p('skiff',1191,3663,59,1.23,level=43.48)
    p('flotsam',1485,3639,-33,1.2,level=43.67)
    h('flood',1491,3623,-71,1.14)
    r.stock(1210,3660,6,'wine')
    r.path([(1203,3668),(1218,3661),(1248,3657),(1256,3656)])


def stoneford(r):
    p,t,h,k = r.put,r.tree,r.house,r.knot
    r.view('stoneford',3411,4668,3460,4668,2.5,4.4)
    r.view('crossing',3405,4703,3465,4660,27,3)
    r.view('river',3455,4649,3438,4669,3.4,4.2)
    r.view('freight',3485,4684,3473,4686,2,2.8)
    r.view('quarry',3569,4717,3600,4726,2,5)
    r.view('customs',3471,4667,3505,4661,2.,3.3)
    r.clear(3440,4668,76)
    r.clear(3508,4666,62)
    r.clear(3381,4666,45)
    r.clear(3578,4719,42)
    r.clear(3610,4731,39)
    p('kingdom.bridge-stone',3440,4668,90,1.30,pivot=True,level=46.50)
    for x,y in [(3427.8,48.20),(3440,50.48),(3452.2,48.20)]:
        for side in (-1,1):
            p('lamp',x,4668+side*3.25,180 if side<0 else 0,1.15,sink=.21,level=y)
    for s in (-1,1):
        for side in (-1,1):
            # Edge vegetation is set below the deck. The entire walking surface stays clear.
            for i in range(9):
                u = 3440+s*8.2-i*side*.34
                v = 4668+side*(6+i*2.1)
                y = 44.28+abs(v-4668)*.031
                p('boulder',u,v,71*i,1.08+.23*(i%3),level=y-2.57)
                p('rush',u-1.58*s,v+.82,43*i,.67,level=y-.7)
                if i%3==0:
                    p('pads',u-3*s,v,33*i,1.15,level=y+.033)
    # Cargo queue and weigh house to the west. The central crossing has mesh collision.
    r.paving([(3385,4656),(3417,4668),(3426,4668)])
    r.paving([(3455,4668),(3517,4668)],1.4)
    r.paving([(3479,4668),(3484,4680),(3528,4682)])
    r.paving([(3490,4667),(3490,4647)])
    for x,z in [(3414,4675),(3421,4678),(3468,4665),(3480,4684),(3496,4681),
                (3519,4660),(3504,4654),(3548,4694),(3576,4717)]:
        r.paint(x,z,14,'dirt',.82)
        r.paint(x,z,9,'rock',.47)
    for x,z,yaw in [(3415,4676,78),(3403,4672,75),(3383,4644,-98),(3489,4687,-88),
                    (3515,4675,-122),(3546,4686,29),(3470,4673,-78)]:
        p('coach',x,z,yaw,.87,sink=.045,solid=(.71,.82))
    for row in [('watch',3390,4646,13,1.26),('cabin',3373,4664,179,1.12),
                ('inn',3396,4683,167,1.14),('store',3412,4652,13,1.19),
                ('loft',3423,4656,12,1.2),('boathouse',3420,4688,91,1.05),
                ('turret',3460,4656,7,1.27),('hall',3476,4646,-7,1.09),
                ('tower',3463,4681,151,1.06),('shelter',3475,4686,177,1.22),
                ('hall',3481,4699,180,1.16),('mill',3459,4698,-89,.93),
                ('loft',3467,4702,100,1.12),('smith',3509,4646,-9,1.05),
                ('cottage',3498,4693,-172,1.22),('lean',3509,4692,-142,1.07),
                ('archive',3534,4644,14,1.18),('store',3550,4650,-4,1.15),
                ('chapel',3559,4675,167,1.03),('cabin',3548,4700,253,1.06),
                ('shelter',3561,4705,-5,1.05),('watch',3550,4677,47,1.13),
                ('cabin',3580,4708,19,1.26),('cabin',3563,4730,-19,.96)]:
        h(*row)
    r.bunting(3505,4668,90,1.1)
    r.market(3501,4653,5,'greengrocer')
    r.market(3513,4654,-15,'awning','wine')
    r.market(3524,4653,-9,'stall','produce')
    r.market(3501,4675,170,'stall','wine')
    r.meal(3495,4651,78)
    r.meal(3406,4680,20)
    for x,z,yaw in [(3425,4673,-62),(3426,4663,-57),(3455,4673,60),(3455,4663,78),
                    (3479,4675,-20),(3482,4661,17),(3517,4663,-9),(3533,4674,55),
                    (3492,4683,22),(3461,4690,31),(3392,4666,55)]:
        p('lamp',x,z,yaw,1.55,sink=.32)
        r.planter(x+.85,z)
    for x,z,turn,kind in [(3380,4644,30,'cargo'),(3411,4675,43,'cargo'),(3421,4681,-17,'grain'),
                          (3414,4680,-45,'wine'),(3426,4684,75,'timber'),(3462,4663,13,'wine'),
                          (3466,4655,60,'timber'),(3470,4651,19,'grain'),(3478,4654,19,'wine'),
                          (3467,4685,29,'wine'),(3474,4680,3,'grain'),(3468,4694,52,'cargo'),
                          (3479,4690,165,'cargo'),(3481,4687,-13,'cargo'),(3484,4689,-9,'cargo'),
                          (3483,4692,-10,'wine'),(3495,4686,178,'grain'),(3504,4686,188,'wine'),
                          (3521,4684,43,'cargo'),(3534,4652,2,'grain'),(3539,4688,180,'timber'),
                          (3551,4694,-10,'wine'),(3559,4699,-57,'timber'),(3575,4714,12,'cargo')]:
        r.stock(x,z,turn,kind)
    for x,z,yaw in [(3418,4679,14),(3469,4678,33),(3506,4687,6),(3493,4660,-18),
                    (3518,4664,-18),(3540,4696,63),(3585,4716,13)]:
        p('board',x,z,yaw+180,1.12,solid=True)
    for x,z in [(3381,4662),(3484,4664),(3494,4677),(3542,4669),(3530,4698)]:
        p('sign',x,z,51,1.35,sink=.38)
    # River bank. The channel follows the editor stream through the bridge.
    for x,z,side in [(3430,4653,-1),(3433,4634,-1),(3431,4618,-1),(3428,4681,-1),
                     (3426,4696,-1),(3430,4713,-1),(3454,4635,1),(3452,4657,1),
                     (3448,4684,1),(3449,4706,1),(3452,4723,1),(3457,4731,1)]:
        t('birch',x+side*2,z,1.9)
        for j in range(7):
            u,v = x+r.seed.uniform(-2,2),z+r.seed.uniform(-5,5)
            if abs(v-4668)<6:
                continue
            p('rush' if j%2 else 'reed',u-2.3*side,v,j*69,.61,sink=.38)
            p('rock',u,v,j*28,r.seed.uniform(.38,1.13),sink=.59)
            k(u+side*1.8,v,4,('shrub','fern','grasses'))
    for x,z,side in [(3440,4668,1),(3440,4668,-1)]:
        for i in range(11):
            v = z+6+i*2
            u = x+side*4-(v-z)*.113
            top = 44.28+(v-z)*.031
            p('pads' if i%2 else 'lotus',u,v,i*24,.94,level=top+.038)
            if i%3==1:
                p('boulder',u+side*2,v,i*67,.8,level=top-1.82,solid='rock')
                p('reed',u+side*1.6,v+.8,i*49,.61,level=top-.55)
    for z,x in [(4645,3450),(4690,3428)]:
        y = 45.62
        p('jetty',x,z,90,.94,level=y)
        r.box('pier',x,z,90,5.15,2.2,9.5,y-1.85)
        p('skiff',x+(5 if z>4668 else -5),z+4,-19,1.2,level=y-1.04)
        for i in (-1,1):
            for j in (-1,1):
                p('post',x+i*4.26,z+j*2.2,0,1.47,level=y-1.69)
        p('cask',x,z+1,level=y+.34)
    for x,z in [(3388,4679),(3404,4690),(3418,4697),(3411,4659),(3385,4667),
                (3466,4637),(3482,4657),(3487,4707),(3507,4702),(3537,4674),
                (3540,4707),(3568,4673),(3551,4637)]:
        t(r.seed.choice(('beech','chestnut','oak')),x,z,r.seed.uniform(.8,1.13))
        k(x,z,9,('posy','fern','shrub','grasses'),2.8)
    for a,b in [((3465,4661),(3480,4661)),((3499,4687),(3511,4687)),
                ((3409,4656),(3417,4660)),((3456,4683),(3453,4693)),
                ((3528,4649),(3540,4654)),((3376,4658),(3392,4665))]:
        r.fringe(a,b)
    r.fence((3416,4694),(3407,4692),'rails')
    r.fence((3492,4695),(3491,4703),'rails')
    r.fence((3520,4687),(3528,4690),'rails')
    r.fence((3545,4684),(3555,4688),'picket')
    # Greyfall. A staggered stone face surrounds the old lifting wheel and tally office.
    r.paint(3602,4728,27,'rock',.94)
    r.paint(3603,4745,22,'rock',.94)
    h('hoist',3606,4744,76,1.14)
    h('derrick',3594,4713,32,1.11)
    r.path([(3578,4722),(3590,4721),(3602,4726),(3614,4729)],5)
    for i in range(9):
        p('track',3582+3*i,4726+.96*i,72,1.07,sink=.06)
    p('orecart',3596,4730.5,69,1.22,solid=True,sink=-.1)
    for x,z,yaw in [(3587,4716,17),(3577,4731,38),(3609,4723,67),(3590,4734,46)]:
        r.stock(x,z,yaw,'timber')
        for i in range(8):
            p('ore',x+r.seed.uniform(-1,1),z-2+r.seed.random(),22*i,r.seed.uniform(1.25,2.9),sink=.11)
    for i,(x,z,s) in enumerate([(3574,4746,.71),(3584,4752,1.02),(3598,4759,1.49),
                              (3618,4758,1.65),(3622,4741,1.17),(3617,4719,1.26),
                              (3606,4708,1.24),(3598,4700,.88),(3582,4696,.73)]):
        p('crag',x,z,40*i,s,sink=3*s,solid='rock')
        p('boulder',x-2,z+(6 if z<4720 else -6),55*i,s*1.6,sink=1.21*s,solid='rock')
        t('pine',x+5,z-4,r.seed.uniform(1,2.1))
        k(x,z-4,6,('rock','fern','shrub','grasses'),3)
