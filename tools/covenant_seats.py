"""Civic works of Valecrown and the mining district of Orndal."""
from covenant_streets import shift


def spire(r,x,z,scale,stages=2,bells=False):
    base = y = r.ground(x,z)-.2
    for _ in range(stages):
        y = r.put('stonekeep',x,z,0,scale,level=y)-.035
    if bells:
        y = r.put('belfry',x,z,0,scale,level=y)-.035
    r.put('finial',x,z,0,scale,level=y)
    r.box('keep',x,z,0,2.58*scale,y-base,2.58*scale,base)


def gate(r,x,z,yaw,asset='barbican',s=2.6,half_span=2.7,pillar=.72,depth=1.):
    r.put(asset,x,z,yaw,s,sink=.12*s)
    for side in (-1,1):
        u,v=shift(x,z,yaw,(half_span-pillar/2)*side*s,0)
        r.box(asset,u,v,yaw,pillar*s,3.8*s,depth*s)
    r.box(asset,x,z,yaw,2*half_span*s,1.8*s,.86*depth*s,r.ground(x,z)+3*s)


def statue(r,x,z,yaw,name='sentinel',s=1.):
    y = r.put('plinth',x,z,yaw,s,solid=True,sink=.2)
    r.put(name,x,z,yaw,s,level=y-.04)
    r.knot(x,z,11,('aster','rose','lily','grasses'),1.9*s)


def valecrown(r):
    p,h,t = r.put,r.house,r.tree
    x,z = 5890,4878
    r.clear(x,z,123)
    r.clear(6110,4598,42)
    r.view('valecrown',5784,z,5850,z,2.5,9)
    r.view('avenue',5842,z,5890,z,2.3,5.4)
    r.view('archive',5891,4872,5908,4846,2,10)
    r.view('court',5875,4896,5895,4875,1.8,3.4)
    r.view('capital',5811,4983,5892,4875,65,2)
    r.view('stores',6093,4598,6116,4599,2,3)
    # Four open customs gates, backed by a walkable circuit. The west gate is taller.
    for yaw in (0,90,180,270):
        u,v = shift(x,z,yaw,0,80)
        gate(r,u,v,yaw,s=3.02)
        for i in (-1,1):
            for j in range(8):
                a,b = shift(u,v,yaw,i*(12+9*j),0)
                top = p('ashlar',a,b,yaw,1.81,sink=.18)
                p('merlon',a,b,yaw,1.81,level=top-.045)
            r.box('curtain',*shift(u,v,yaw,43.5*i,0),yaw,72,9.5,.9)
            spire(r,*shift(u,v,yaw,9.1*i,0),2.38,2,yaw==270)
            spire(r,*shift(u,v,yaw,45*i,0),1.98,2)
            statue(r,*shift(u,v,yaw,7*i,7),yaw,'lion',1.6)
        spire(r,*shift(u,v,yaw,80,0),2.62,2,True)
    # Palace precinct and twin belfries on either side of the public index.
    h('manor',5912,4849,2,1.46)
    h('archive',5923,4865,-5,1.13)
    h('archive',5902,4865,-3,1.12)
    spire(r,5925,4838,3.3,3,True)
    spire(r,5901,4838,2.82,2,True)
    gate(r,5912.4,4866,0,s=1.82)
    r.paving([(5912,4878),(5912,4860)],1.22)
    r.path([(5912,4878),(5912,4860)],5,'rock')
    for u,v,turn in [(5905,4871,7),(5920,4871,14),(5911,4893,-91),(5874,4855,93)]:
        statue(r,u,v,turn,'regent' if v==4893 else 'sentinel',1.56)
    # The old king faces the lists. Quieter streets are narrower than the processional road.
    r.paint(x,z,30,'rock',.95)
    for u,v in [(5876,4890),(5900,4894),(5878,4862),(5899,4860),
                (5856,4899),(5861,4915),(5866,4864),(5917,4907)]:
        r.paint(u,v,15,'rock',.84)
    p('jets',5879,4891,0,1.67,solid=True)
    p('rosette',5879,4891,0,1.35,sink=.258)
    statue(r,5879,4867,105,'king',2.02)
    p('rosette',5879,4867,0,1.12,sink=.23)
    for dz in (-2.1,2.1):
        r.paving([(5798,z+dz),(5977,z+dz)],1.38)
    r.paving([(5890,4789),(5890,4959)],1.51)
    r.paving([(5844,4827),(5844,4929),(5936,4929),(5936,4827),(5844,4827)],1.23)
    for u in (5821,5836,5851,5866,5881,5898,5913,5928,5943,5958):
        for side in (-1,1):
            v = z+side*6.4
            p('lamp',u,v,180 if side<0 else 0,1.56,sink=.38)
            r.planter(u+.74,v)
            r.planter(u-.74,v)
    for v in (4809,4821,4835,4855,4901,4920,4936,4947):
        for s in (-1,1):
            t('lime',x+s*5,v,1.18)
            r.knot(x+s*5,v,6,('aster','rose','grasses','sunflower'))
    for u in (5829,5855,5868,5909,5923,5954):
        r.bunting(u,4878,90,1.23)
    for v in (4827,4929):
        r.bunting(5890,v,0,1.16)
    # The cloth and fruit markets, court of petitions, chapel and lodging streets.
    for u,v,turn,name,scale in [
            (5860,4846,12,'chapel',1.63),(5877,4843,-12,'archive',1.41),
            (5860,4865,2,'hall',1.09),(5826,4862,-7,'inn',1.12),
            (5826,4841,95,'smith',1.17),(5827,4894,177,'barn',1.22),
            (5820,4911,114,'lean',1.2),(5832,4916,94,'turret',1.36),
            (5859,4917,187,'hall',1.15),(5880,4913,98,'dormer',1.17),
            (5906,4911,265,'inn',1.32),(5925,4915,-92,'turret',1.46),
            (5924,4897,187,'archive',1.44),(5950,4864,0,'turret',1.6),
            (5959,4851,12,'store',1.18),(5949,4836,41,'lean',1.2),
            (5953,4893,189,'chapel',1.24),(5950,4915,177,'hall',1.05)]:
        h(name,u,v,turn,scale)
    p('cupola',5820,4850,0,1.34,solid=True)
    p('cupola',5868,4839,0,1.24,solid=True)
    p('cupola',5927,4905,0,1.3,solid=True)
    for j,v in enumerate((4814,4943)):
        r.path([(5818,v),(5889,v),(5963,v)],4.4,'rock')
        for i,u in enumerate([5821,5835,5851,5867,5878,5902,5915,5928,5940,5952]):
            turn = 180*j+r.seed.uniform(-9,9)
            b = v+(7 if j else -7)+r.seed.uniform(-.8, .8)
            h(('turret','dormer','lean','store','cottage')[(i+2*j)%5],u,b,turn,r.seed.uniform(1.02,1.38))
            r.stock(u+2.2,v+(-3 if j else 3),turn,['wine','timber','produce'][i%3])
            if i%2:
                t('chestnut',u-5.8,v+(5 if j else -5),.98)
    for u,v,turn,kind,supplies in [(5855,4888,0,'greengrocer','produce'),(5864,4888,0,'stall','wine'),
                                  (5856,4906,177,'awning','grain'),(5866,4906,183,'stall','produce'),
                                  (5874,4906,-169,'greengrocer','produce'),(5901,4899,177,'stall','wine'),
                                  (5910,4900,184,'awning','grain'),(5931,4887,-87,'greengrocer','produce')]:
        r.market(u,v,turn,kind,supplies)
    for u,v,turn in [(5857,4897,7),(5864,4896,0),(5902,4903,-2),(5911,4903,5),
                     (5827,4872,0),(5837,4864,79)]:
        r.meal(u,v,turn)
    for u,v,turn in [(5837,4888,-5),(5945,4893,-25),(5901,4922,99),(5819,4832,-106)]:
        p('coach',u,v,turn,1,solid=True)
        r.stock(u+4,v,turn,'cargo')
    for u,v in [(5879,4885),(5879,4897),(5873,4892),(5884,4891)]:
        p('seat',u,v,90 if v in [4891,4892] else 0,1.26,solid=True)
    for u,v in [(5817,4870),(5838,4853),(5849,4851),(5877,4855),(5867,4856),
                (5823,4905),(5851,4911),(5870,4912),(5876,4899),(5901,4886),
                (5917,4888),(5944,4905),(5944,4847),(5959,4872),(5961,4912)]:
        t('beech' if u%2 else 'oak',u,v,.82)
        k = ('aster','rose','lily','grasses')
        r.knot(u,v,15,k,2.58)
    for v in (4821,4935):
        for u in (5854,5872,5899,5918):
            r.fringe((u,v),(u+9,v))
    # The old watch farms now sit inside the outer wards. Keep the stand's
    # jitter and planting sequence, moving the trees to the city perimeter.
    for u,v in [(5794,4852),(5797,4902),(5834,4785),(5962,4971),(5980,4908)]:
        h('cottage',u,v,34,1.2)
        r.stock(u+5,v+1,20,'grain')
        t('apple',u-5,v,.99)
    for i in range(88):
        u,v = shift(x,z,i*360/88,0,r.seed.uniform(93,119))
        if min(abs(u-x),abs(v-z))<6 or (abs(u-x)<89 and abs(v-z)<89):
            continue
        if abs(u-x) >= abs(v-z):
            v = z + 137*(v-z)/abs(u-x)
            u = x + (-152 if u<x else 147) + .11*(abs(u-x)-106)
        else:
            u = x + 145*(u-x)/abs(v-z)
            v = z + (-162 if v<z else 126) + .11*(abs(v-z)-106)
            if v<z and u-x>47:
                u += 12
        t('oak' if i%3 else 'chestnut',u,v,r.seed.uniform(.78,1.18))
        r.knot(u,v,7,('hedge','shrub','lily'),3)
    # North Stores bakehouse, the missing flour, two outgoing wagons and the night watch.
    r.paint(6110,4598,18)
    h('barn',6100,4586,6,1.22)
    h('hall',6122,4599,-85,1.16)
    h('dormer',6114,4583,19,1.28)
    h('shelter',6109,4612,165,1.17)
    h('watch',6082,4609,-14,1.17)
    p('well',6104,4605,37,1.36,solid=True)
    p('wagon',6094,4606,98,1.07,solid=True)
    p('coach',6084,4590,118,.96,solid=True)
    for u,v in [(6095,4593),(6100,4593),(6105,4592),(6114,4590),(6116,4604),(6111,4608)]:
        r.stock(u,v,11,'grain')
    r.meal(6116,4595,-88)
    r.fence((6100,4613),(6089,4613),'rails')
    for u,v in [(6080,4588),(6094,4578),(6113,4618),(6099,4614),(6121,4614)]:
        t('beech',u,v,1.06)
        r.knot(u,v,9)


def orndal(r):
    p,t,h = r.put,r.tree,r.house
    r.clear(1568,1732,80)
    r.clear(1968,1932,37)
    r.clear(1968,1900,34)
    r.view('orndal',1568,1771,1568,1720,2.1,7)
    r.view('forge',1572,1730,1555,1720,1.7,4)
    r.view('district',1628,1787,1564,1726,34,4)
    r.paint(1568,1732,31,'rock',.88)
    r.path([(1568,1778),(1568,1686)],7,'rock')
    r.path([(1514,1732),(1631,1732)],5.4,'rock')
    r.paving([(1568,1792),(1568,1686)],1.52)
    r.paving([(1516,1732),(1634,1732)],1.31)
    for v in (1777,1696):
        gate(r,1568,v,0,'dragons',1.92,3.91,1.23)
        for s in (-1,1):
            p('elder',1568+11*s,v,156 if v>1732 else -16,1.21,solid=True)
            h('platform',1568+18*s,v+1,0,1.54)
            r.fence((1568+21*s,v),(1568+39*s,v),'timbers',1.3)
            r.fence((1568+39*s,v),(1568+45*s,v+(-9 if v>1732 else 9)),'timbers',1.3)
    for u,v,turn,s in [(1525,1718,88,2.01),(1541,1708,73,1.72),
                       (1555,1705,8,1.92),(1582,1714,2,2.65),(1599,1706,-62,1.72),
                       (1542,1754,96,1.72),(1555,1760,8,1.61),(1584,1761,182,1.9),
                       (1601,1757,258,2),(1611,1718,-6,1.51)]:
        h('lodge',u,v,turn,s)
        r.knot(u+3,v+4,5,('shrub','fern','rock','grasses'),2.5)
    h('smith',1551,1720,4,1.22)
    h('hoist',1524,1752,99,1.12)
    h('derrick',1532,1740,42,1.11)
    h('shelter',1586,1744,174,1.3)
    h('watch',1616,1746,-104,1.05)
    h('cabin',1598,1720,-41,1.23)
    p('bell',1561,1725,2,1.38,sink=.63,solid=True)
    p('board',1574,1724,123,1.38,solid=True)
    p('totem',1559,1743,-119,1.5,solid=True)
    p('totem',1577,1743,119,1.5,solid=True)
    p('well',1548,1744,44,1.41,solid=True)
    p('orecart',1543,1736,91,1.36,solid=True)
    p('wagon',1598,1740,89,1.13,solid=True)
    for u,v,turn in [(1552,1726,7),(1571,1758,92),(1587,1738,6),(1533,1747,94),(1603,1712,10)]:
        r.stock(u,v,turn,'timber')
        for i in range(9):
            p('ore',u+r.seed.uniform(-2,2),v+2+r.seed.random(),19*i,r.seed.uniform(.9,2.2),sink=.08)
    for u,v,turn in [(1554,1749,3),(1598,1727,14),(1606,1744,179),(1546,1712,-42)]:
        r.stock(u,v,turn,'cargo')
        r.stock(u+4,v,turn,'wine')
    for u,v in [(1552,1738),(1576,1750),(1600,1726),(1582,1726)]:
        r.meal(u,v)
    # Borin lights each vacant crew hook. An empty rack is visible behind his shift change.
    for j in range(7):
        u = 1574.5+j*1.06
        y = p('post',u,1738.7,0,1.13,sink=.18)
        if j not in (1,4):
            p('lantern',u,1738.7,0,.92,level=y-.02)
    for j in range(5):
        for s in (-1,1):
            v = 1746+j*7
            p('lamp',1568+s*4.64,v,90*s,1.45,sink=.43)
            p('coal',1568+s*5.45,v,11,1.27)
    for i in range(6):
        p('track',1520+i*4.46,1735.8,90,1.5,sink=.14)
    for i,(u,v,scale) in enumerate([(1512,1714,2.3),(1521,1697,1.95),(1532,1688,1.83),
            (1546,1679,2.24),(1559,1671,1.53),(1574,1668,2.58),(1595,1670,2.43),
            (1617,1688,1.94),(1630,1710,1.44),(1648,1783,1.62),(1632,1795,1.11),
            (1535,1785,1.21),(1519,1773,1.72),(1507,1744,1.22)]):
        p('crag',u,v,i*39,scale,sink=3.6*scale,solid='rock')
        for j in range(4):
            a,b = u+r.seed.uniform(-7,7),v+r.seed.uniform(-9,9)
            p('boulder',a,b,i*81,r.seed.uniform(.9,2.1),sink=1.28,solid='rock')
            t('pine',a+1,b-1,r.seed.uniform(1.28,2.6))
    for u,v in [(1540,1727),(1593,1759),(1585,1697),(1542,1765),(1610,1739),
                (1529,1726),(1538,1760),(1600,1748),(1618,1725),(1582,1784),(1551,1790)]:
        t('pine',u,v,1.73)
        r.knot(u,v,6,('fern','shrub','grasses'),2)
    old_mine(r)


def old_mine(r):
    """Cut-and-cover working. The avatar walks on the same graded heightfield under its roof."""
    p,h = r.put,r.house
    r.view('mine',1968,1938,1968,1916,2,4)
    r.view('tunnel',1968,1916,1968,1892,1.75,1.6)
    r.view('haul',1959,1932,1972,1917,2.3,4.4)
    r.paint(1968,1928,24,'rock',.84)
    r.path([(1968,1937),(1968,1889)],6.2,'rock',.97)
    floor = r.ground(1968,1927)
    mouth, pitch, count = 1922., 5.4, 7
    end = mouth-count*pitch
    # Tunnel roof sits above the cut. Independent box collision leaves a clear 4.7m corridor.
    for i in range(count):
        z = mouth-pitch*(i+.5)
        p('gallery',1968,z,0,1.807,level=floor-.11)
        p('track',1968,z,0,1.8,level=floor-.076)
        p('brace',1968,z+2.61,0,1.76,level=floor-.27)
        side = 1 if i%2==0 else -1
        r.light(1968+side*1.34,floor+1.93,z+2.61,155000,7)
        tip = p('lantern',1968+side*1.69,z+2.61,0,1.26,level=floor+1.65)
        p('bracket',1968+side*2.18,z+2.61,90,.57,level=tip-.043)
        p('morels',1968-side*1.92,z+1,90,.72,sink=.07)
        for j in range(3):
            p('ore',1968+side*1.92,z-1.9+j*.56,j*33,1.14,sink=.09)
        p('boulder',1968,z,i*80,2.43,level=floor+4.25)
        for s in (-1,1):
            p('crag',1968+s*(11.9 if i else 9.45),z-1.24,i*153,1.18+.13*(i%3),sink=3.1)
    for offset in (0.,-12.,-24.):
        p('shelf',1968,mouth-9+offset,0,1.04,level=floor+4.42)
    z = (mouth+end)*.5
    # The top of the gallery reaches above the entrance beam. Fit the lower
    # edge to the braces, including the projecting portal, so the third-person
    # eye retracts below the timbers before the player walks under them.
    r.box('vault',1968,z+.72,0,12.,4.2,pitch*count+1.44,floor+3.42)
    for s in (-1,1):
        r.box('mine wall',1968+s*8.5,z,0,12.3,10,pitch*count,floor-.4)
        for i in range(4):
            p('boulder',1968+s*(6.8+i*2.8),mouth+1+1.16*i,i*53,1.62,sink=1.74,solid='rock')
    p('collapse',1968,end+.98,0,1.87,sink=.38)
    p('scree',1968,end+2.29,180,1.6,sink=.62)
    p('shelf',1968,end-6.84,0,1.17,sink=2.8)
    r.box('fall',1968,end-5,0,16,13,15,floor-.4)
    for s in (-1,1):
        p('boulder',1968+s*4.8,mouth-1.04,32*s,1.88,level=floor+3.78)
        p('boulder',1968+s*6.03,mouth-.52,68*s,1.77,level=floor+.32)
    p('portal',1968,mouth+.4,0,1.92,level=floor-.21)
    p('track',1968,mouth+2.7,0,1.8,level=floor-.076)
    for u,v in [(1964.4,1925.4),(1971.6,1925.4)]:
        p('lamp',u,v,16,1.53,sink=.44)
        p('coal',u,v+1,9,1.27)
    h('derrick',1951,1916,47,1.32)
    h('lodge',1982,1942,-155,1.57)
    h('cabin',1950,1942,142,1.28)
    h('platform',1941,1923,6,1.21)
    for u,v in [(1957,1925),(1976,1936),(1951,1937),(1958,1943)]:
        r.stock(u,v,23,'cargo')
    p('orecart',1963.5,1928,39,1.46,solid=True)
    p('wagon',1954,1926,37,1.03,solid=True)
    r.meal(1976,1943,34)
    r.fence((1986,1932),(1982,1922),'timbers')
    r.fence((1964,1944),(1955,1947),'rails')
