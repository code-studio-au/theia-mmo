#!/usr/bin/env python3
"""Prepare the clean Millhaven–Stoneford authoring draft from a local Covenant terrain and asset library."""

from argparse import ArgumentParser
from functools import cache
from hashlib import sha256
from pathlib import Path
from random import Random
from struct import pack, unpack
import json
import math
import shutil


ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / 'content/zones/covenant'
WOLF = 'theia.dev.training-creature'


def read(path):
    return json.loads(path.read_text())


def write(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')


RIVER = [(3438, 4596), (3441, 4617), (3443, 4640), (3440, 4668),
         (3437, 4694), (3440, 4716), (3447, 4739), (3456, 4756)]


def river_x(z):
    for (x0, z0), (x1, z1) in zip(RIVER, RIVER[1:]):
        if z0 <= z <= z1:
            return x0 + (x1 - x0) * (z - z0) / (z1 - z0)
    return None


def smoothstep(value):
    t = min(1., max(0., value))
    return t * t * (3 - 2 * t)


def terrain_with_river(ground, output):
    """Derive a crossing channel on the existing 2 m grid, retaining all other samples."""
    manifest = read(ground / 'terrain.manifest.json')
    assert manifest['schema'] == 2 and manifest['samples_per_axis'] == 65
    output.mkdir()
    ox, oz = manifest['chunk_origin']
    nx, nz = manifest['chunks_xz']
    changed = []
    for tz in range(oz, oz + nz):
        for tx in range(ox, ox + nx):
            name = f'tile_{tx}_{tz}.height'
            if tx * 128 > 3472 or (tx + 1) * 128 < 3418 or tz * 128 > 4756 or (tz + 1) * 128 < 4596:
                shutil.copyfile(ground / name, output / name)
                continue
            raw = (ground / name).read_bytes()
            values = list(unpack('<4225f', raw[24:]))
            old = values.copy()
            for iz in range(65):
                z = tz * 128 + 2 * iz
                centre = river_x(z)
                if centre is None:
                    continue
                fade = smoothstep(min(z - 4596, 4756 - z) / 18.)
                bed = 43.25 + abs(z - 4668) * 0.032
                for ix in range(65):
                    x = tx * 128 + 2 * ix
                    blend = fade * smoothstep((13. - abs(x - centre)) / 7.)
                    i = iz * 65 + ix
                    values[i] -= max(0., values[i] - bed) * blend
            data = raw if values == old else raw[:24] + pack('<4225f', *values)
            if data != raw:
                changed.append([tx, tz])
            (output / name).write_bytes(data)
            manifest['tiles'][(tz - oz) * nx + tx - ox] = list(sha256(data).digest())
    manifest['content_id'] = 'theia.terrain.covenant-settlements'
    write(output / 'terrain.manifest.json', manifest)
    identity = list(sha256(b'theia-saved-height-terrain-v2\0' + (output / 'terrain.manifest.json').read_bytes()).digest())
    return identity, changed


def surface_sampler(ground):
    @cache
    def tile(tx, tz):
        return unpack('<4225f', (ground / f'tile_{tx}_{tz}.height').read_bytes()[24:])

    def surface(x, z):
        tx, tz = int(x // 128), int(z // 128)
        u, v = (x % 128) / 2, (z % 128) / 2
        i, j = int(u), int(v)
        u, v = u - i, v - j
        samples = tile(tx, tz)
        index = 65 * j + i
        a, b, c, d = (samples[k] for k in (index, index + 1, index + 65, index + 66))
        return a + (b - a) * u + (c - a) * v if u + v <= 1 else d + (c - d) * (1 - u) + (b - d) * (1 - v)

    return surface


class Layout:
    def __init__(self, surface, catalog):
        self.height = surface
        self.catalog = {item['id']: item for item in catalog['assets']}
        self.edits = []
        self.serial = 2000

    def id(self):
        self.serial += 1
        return self.serial

    def feet(self, x, z):
        return [x, round(self.height(x, z), 5), z]

    def put(self, collection, **record):
        record.setdefault('id', self.id())
        key = {'spawn_group': 'group', 'quest_area': 'area'}.get(collection, collection)
        self.edits.append({'op': f'put_{collection}', key: record})

    def paint(self, x, z, surface='dirt', radius=5.6, blend=0.86):
        self.edits.append(dict(op='paint_terrain', paint=dict(
            centre=[round(x, 2), round(z, 2)], radius_metres=radius, surface=surface, blend=blend)))

    def road(self, name, points, width=5., paint=True):
        for start in range(0, len(points) - 1, 61):
            section = points[start:start + 62]
            self.put('path', name=name if len(points) <= 62 else f'{name} {start // 61 + 1}',
                     kind='road', width_metres=width, points=[self.feet(*p) for p in section])
        if not paint:
            return
        for a, b in zip(points, points[1:]):
            count = math.ceil(math.dist(a, b) / 2.1)
            for step in range(count):
                x, z = (c + (d - c) * step / count for c, d in zip(a, b))
                self.paint(x, z, radius=max(4., width))
        self.paint(*points[-1], radius=max(4., width))

    def scenery(self, name, asset, x, z, yaw=0., scale=1., height=None, grounded=True):
        asset = 'synty.' + asset
        lo, hi = self.catalog[asset]['bounds']
        centre_x, centre_z = ((lo[i] + hi[i]) * 0.5 * scale for i in (0, 2))
        angle = math.radians(yaw)
        px = x - math.cos(angle) * centre_x - math.sin(angle) * centre_z
        pz = z + math.sin(angle) * centre_x - math.cos(angle) * centre_z
        y = self.height(x, z) if height is None else height
        if grounded:
            y -= lo[1] * scale
        self.put('scenery', name=name, asset=asset, position=[round(px, 5), round(y, 5), round(pz, 5)],
                 yaw_degrees=yaw, scale=scale)

    def block(self, name, x, z, size, bottom=None):
        y = self.height(x, z) - 0.35 if bottom is None else bottom
        self.edits.append(dict(op='place', object=dict(id=self.id(), name=name, primitive='box',
                               pose=dict(position=[x, y + size[1] / 2, z], size=size, yaw_degrees=0.))))

    def shed(self, name, x, z, width, depth, height):
        """Collision-bearing greybox with a three metre south-facing opening."""
        y = self.height(x, z) - 0.50
        for side in (-1, 1):
            self.block(f'{name} side wall', x + side * (width / 2 - .3), z, [.6, height, depth], y)
            self.block(f'{name} door jamb', x + side * (width + 3.) / 4., z + depth / 2 - .3,
                       [(width - 3.) / 2., height, .6], y)
        self.block(f'{name} back wall', x, z - depth / 2 + .3, [width, height, .6], y)
        self.block(f'{name} roof', x, z, [width + .65, .5, depth + .65], y + height)

    def contact(self, number, name, definition, x, z, yaw, appearance, assist=None):
        settings = {'appearance': appearance}
        if assist is not None:
            settings['assist'] = assist
        self.put('marker', id=number, name=name, kind='npc', position=self.feet(x, z),
                 yaw_degrees=yaw, radius_metres=1., definition=definition, npc=settings)

    def pack(self, number, name, creature, rank, x, z, width, depth, count, radius, respawn=30):
        corners = [(x, z), (x + width, z), (x + width, z + depth), (x, z + depth)]
        heights = [self.height(*p) for p in corners + [(x + width / 2, z + depth / 2)]]
        self.put('spawn_group', id=number, name=name, creature=creature, rank=rank, enabled=True,
                 volume=dict(polygon=corners, min_y=min(heights) - 4, max_y=max(heights) + 4),
                 target_alive=count, respawn_seconds=respawn, roam_radius_metres=radius, seed=number * 29)


def author(layout, previous, contacts):
    road = read(CONTENT / 'road.json')
    layout.road('Millhaven to Stoneford freight road', road, 5.8)
    layout.road('Stoneford crossing and warehouse road',
                [(3417, 4668), (3425, 4668), (3440, 4668), (3456, 4668), (3477, 4668), (3518, 4668)], 5.4)
    layout.road('Valecrown road approach', [(3518, 4668), (3540, 4666), (3564, 4659), (3600, 4655),
                                           (3658, 4657), (3716, 4665), (3750, 4670)], 5.5)
    layout.road('Greyfall Quarry work track', [(3518, 4668), (3530, 4682), (3535, 4697),
                                               (3552, 4710), (3578, 4723), (3602, 4730)], 4.8)
    layout.road('Millhaven village lane', [(1328, 3648), (1328, 3632), (1328, 3614), (1329, 3598)], 4.8)
    layout.road('North field and ancient tree trail', [(1329, 3598), (1354, 3590), (1380, 3584),
                                                        (1403, 3575), (1412, 3568)], 4.1)
    layout.road('Millhaven western grove track', [(1282, 3637), (1272, 3620), (1260, 3604),
                                                  (1246, 3596), (1238, 3588)], 4.0)
    layout.road('Eastern farm lane', [(1331, 3632), (1348, 3640), (1378, 3659), (1406, 3676)], 4.4)
    layout.road('South farm lane', [(1265, 3730), (1242, 3732), (1219, 3742)], 4.3)
    layout.road('Stoneford market court', [(3489, 4668), (3498, 4660), (3511, 4659), (3530, 4658)], 4.4)
    layout.road('Millhaven farm lanes', [(1295, 3636), (1291, 3657), (1279, 3682), (1258, 3703)], 4.8)
    layout.put('path', name='Stoneford river', kind='stream', width_metres=11.,
               points=[[x, round(44.28 + abs(z - 4668) * .031 - (2.1 if z in (4596, 4756) else 0.), 3), z]
                       for x, z in RIVER])
    layout.scenery('Stoneford stone bridge', 'kingdom.bridge-stone', 3440, 4668, 90., 1.30,
                   height=46.75, grounded=False)

    for name, x, z, yaw, scale in [
        ('Millhaven farmhouse', 1307, 3647, 180, 1.20),
        ('Holt family shop', 1306, 3624, 180, 1.12),
        ('Village field cottage', 1307, 3601, 90, 0.95),
        ('South tenant farmhouse', 1238, 3692, 0, 1.16),
        ('Cooper’s cottage', 1355, 3650, 18, 1.03),
        ('Roadside store', 1244, 3649, 45, .95),
        ('Lower Creek farmhouse', 1234, 3720, 22, 1.16),
        ('Eastfield farmhouse', 1381, 3675, 270, 1.13),
        ('Longacre farmhouse', 1404, 3661, 106, 1.23),
        ('Stoneford riverside worker cottage', 3467, 4706, 75, .98),
        ('Stoneford loft house', 3555, 4647, 34, 1.18),
        ('Stoneford inn', 3495, 4649, 180, 1.4),
        ('Perrin’s trade house', 3471, 4646, 180, 1.2),
        ('Crossing tollhouse', 3416, 4655, 10, 1.02),
        ('North market home', 3523, 4646, 160, 1.12),
        ('Market row home', 3542, 4640, 180, 1.13),
        ('Stoneford riverside mill', 3455, 4690, 90, 1.32),
    ]:
        index = 2 if name in ('Cooper’s cottage', 'Crossing tollhouse', 'Roadside store', 'Longacre farmhouse', 'Lower Creek farmhouse', 'Stoneford loft house', 'Eastfield farmhouse', 'Stoneford riverside worker cottage', 'Millhaven farmhouse', 'North market home', 'Cooper’s cottage', 'Market row home', 'Village field cottage') else 1
        layout.scenery(name, f'kingdom.hut-0{index}', x, z, yaw, scale, grounded=False)
    for name, x, z, width, depth, height in [
        ('Millhaven granary', 1273, 3664, 11, 8, 4.2),
        ('Millhaven hay barn', 1233, 3679, 12, 11, 5.2),
        ('Stoneford warehouse', 3482, 4690, 18, 11, 5.6),
        ('Stoneford freight store', 3506, 4690, 12, 11, 4.8),
        ('Market smithy', 3543, 4685, 12, 9, 4.6),
        ('Covered market shed', 3511, 4654, 9, 6, 3.4),
        ('Eastfield ox shed', 1379, 3690, 10, 7, 3.6),
        ('Longacre threshing barn', 1421, 3665, 12, 9, 4.1),
        ('Stoneford stock barn', 3561, 4692, 14, 9, 4.7),
        ('Greyfall Quarry shift office', 3581, 4710, 9, 7, 3.8),
        ('Greyfall Quarry pit head', 3614, 4732, 11, 9, 5.2),
    ]:
        layout.shed(name, x, z, width, depth, height)
    for x, z in [(3436, 4628), (3444, 4642), (3445, 4693), (3439, 4701), (3451, 4732)]:
        layout.scenery('Riverbank reeds', 'farm.reeds-01', x, z, 34, 1.5)
    layout.scenery('Stoneford mill wheel', 'kingdom.wheel', 3449, 4690, 90, 1.2,
                   height=45.5, grounded=False)
    layout.scenery('Millhaven roadside wreck', 'kingdom.broken-cart', 1240, 3629, 42, 1.2)
    layout.scenery('Market anvil', 'kingdom.anvil', 3543, 4694, 60, 1.12)
    for x, z in [(1270, 3672), (1249, 3682), (3420, 4676), (3465, 4677),
                 (3488, 4699), (3515, 4699), (3591, 4721)]:
        layout.scenery('Working freight cart', 'kingdom.grain-cart', x, z, 65, 1.24)
        layout.scenery('Stacked freight', 'kingdom.crate', x + 1.4, z + 1.5, 15, 1.28)
        layout.scenery('Oaken barrel', 'kingdom.barrel', x + 2.05, z + 1.9, 40, 1.0)
    for x0, z0 in [(1233, 3703), (1264, 3650), (1349, 3664)]:
        for ix in range(4):
            for iz in range(2):
                x, z = x0 + ix * 4.2, z0 + iz * 5.6
                layout.scenery('Tilled crop rows', 'farm.crop-rows', x, z, 0, .78)
                layout.scenery('Pumpkin crop', 'farm.pumpkin-01-m', x - 1.1, z - .7, 21 * ix, .84)
                layout.paint(x, z, radius=5., blend=.80)
        for ix in range(7):
            layout.scenery('Farm split-rail fence', 'kingdom.split-rail-fence', x0 - 2 + ix * 2.55, z0 + 11., 0, 1.02)
    # More field acreage sits behind working yards, clear of the through road.
    for name, x0, z0, angle in [
        ('Lower Creek wheat', 1206, 3749, -10),
        ('Eastfield grain', 1370, 3703, 8),
        ('Longacre field', 1408, 3682, 5),
    ]:
        for index in range(5):
            x = x0 + index * 6.4
            layout.scenery(name + ' ridges', 'farm.crop-rows', x, z0, angle, 1.36)
            layout.scenery(name + ' crop', 'farm.wheat-field', x, z0 + 1., angle, 1.08)
            layout.paint(x, z0, radius=6.7, blend=.77)
        for slot in range(7):
            layout.scenery('Long field split-rail', 'kingdom.split-rail-fence',
                           x0 - 3.6 + slot * 4.55, z0 + 10., 0, 1.86)
        for slot in range(3):
            layout.scenery('Field boundary return', 'kingdom.split-rail-fence',
                           x0 - 5.7, z0 + 7.7 - slot * 4.54, 90, 1.86)
        layout.scenery('Kept seed and sacks', 'farm.grain-bag', x0 - 4.2, z0 - 4., 50, 1.2)
        layout.scenery('Cut wheat at the gate', 'farm.wheat-cut', x0 + 5.0, z0 - 5.1, 40, 1.2)
    for name, x, z in [('Millhaven village well', 1324, 3650), ('Lower Creek field well', 1214, 3737),
                       ('Stoneford market well', 3501, 4655), ('Stoneford caravan well', 3410, 4678)]:
        layout.scenery(name, 'kingdom.well-plinth', x, z, 20., 1.22)
        floor = layout.height(x, z)
        for side in (-1, 1):
            layout.block(name + ' frame post', x + 1.06 * side, z, [.22, 2.5, .22], floor)
        layout.block(name + ' hoist crossbar', x, z, [2.53, .22, .25], floor + 2.33)
        layout.scenery('Water bucket supply', 'kingdom.barrel', x + 1.7, z + 0.8, 70, .75)
    for x, z, yaw in [(3491, 4659, 180), (3523, 4654, 160), (3510, 4680, 10), (3422, 4679, 35)]:
        layout.scenery('Canvas market and caravan stall', 'kingdom.trade-tent', x, z, yaw, 1.15)
        stock = 'kingdom.freight-crates' if x == 3510 else 'kingdom.crate'
        layout.scenery('Market deliveries', stock, x + 2.1, z + .6, yaw, .95)
        layout.scenery('Stored grain sacks', 'kingdom.sacks', x - 1.6, z + 1.5, yaw + 20, 1.05)
    for x, z in [(3468,4687), (3488,4701), (3509,4698), (3530,4698), (3585,4721), (3596,4737)]:
        layout.scenery('Stowed warehouse freight and tools', 'kingdom.crate', x, z, 76, 1.32)
        layout.scenery('Cloth sack beside cargo', 'kingdom.sacks', x + 0.8, z + 1.1, 40, .95)
    for x, z in [(3420, 4658), (3468, 4660), (3482, 4660), (3526, 4675), (3553, 4677)]:
        layout.scenery('Stoneford low field wall', 'kingdom.wall', x, z, 20, .8)
    for x, z in [(1238, 3688), (1253, 3699), (1276, 3678), (1262, 3656)]:
        layout.scenery('Hay stack', 'farm.hay-bale-square-01', x, z, 24, 1.06)
    for x, z in [(1254, 3643), (1331, 3782), (2181, 4031), (2827, 4156),
                 (3411, 4674), (3509, 4672), (3541, 4696)]:
        layout.scenery('Road junction sign', 'farm.signpost', x, z, 90, 1.4)

    rng = Random(611)
    mill_sites = [(1217, 3599), (1256, 3550), (1290, 3697), (1348, 3600), (1396, 3618), (1448, 3573)]
    stone_sites = [(3398, 4642), (3466, 4628), (3504, 4619), (3520, 4714), (3569, 4729), (3620, 4702)]
    for sites, species, stones, plants in [
        (mill_sites, ('farm.tree-01', 'farm.tree-apple-grown-01'), 'forest.pebbles', 'farm.flowers-02'),
        (stone_sites, ('kingdom.tree-pine-cluster-01', 'kingdom.tree-pine-cluster-02'), 'kingdom.path-rock-group-02', 'enchanted.undergrowth-fern-04'),
    ]:
        for x, z in sites:
            for index in range(2):
                layout.scenery('Woodland edge', species[index], x + index * 5., z + index * 4., rng.randrange(360), rng.uniform(.85, 1.2))
            layout.scenery('Low ground cover', plants, x + 4.2, z - 1.4, rng.randrange(360), 1.08)
            layout.scenery('Roadside stone group', stones, x + 2.9, z - 3.8, rng.randrange(360), .95)
    layout.scenery('Elowen’s ancient hollow', 'forest.tree-trunk', 1431, 3564, 44, 1.42, grounded=False)
    for x, z, asset, scale in [(3562, 4726,'rock-cliff-02',.58), (3592, 4744,'rock-cliff-04',.67),
                               (3619,4730,'rock-cliff-05',.71), (3602,4743,'rock-chunk-01',1.16),
                               (3622,4716,'boulder-04',1.8), (3429,4637,'boulder-02',1.5)]:
        layout.scenery('Exposed stone and quarry spoil', 'kingdom.' + asset, x, z, rng.randrange(360), scale)
        layout.paint(x, z, 'rock', 8., .85)
    for index in range(22, len(road) - 14, 19):
        a, p, b = road[index-1:index+2]
        dx, dz = b[0] - a[0], b[1] - a[1]
        distance = math.hypot(dx, dz)
        offset = rng.choice((-1, 1)) * rng.uniform(8.5, 14.)
        x, z = p[0] + dz * offset / distance, p[1] - dx * offset / distance
        choice = ('farm.tree-02', 'farm.flowers-01', 'kingdom.path-rock-group-03',
                  'kingdom.tree-pine-cluster-02', 'farm.reeds-02')[(index // 12) % 5]
        layout.scenery('Freight road verge', choice, x, z, rng.randrange(360), rng.uniform(.75, 1.22))

    previous_markers = {m['id']: m for m in previous['markers']}
    looks = {item['npc']: item['appearance'] for item in read(ROOT / 'content/characters/npc-looks.json') if item['npc']}
    for number, name, x, z, yaw in [
        (1000, 'Alden, Village Guide', 1331, 3638, 320),
        (1002, 'Bram, Village Steward', 1276, 3670, 8),
        (1003, 'Mara, Millhaven Weapons Merchant', 1313, 3606, 70),
        (1004, 'Ranger Elowen', 1350, 3594, 225),
        (1005, 'Rowan, Field Hand', 1346, 3675, 275),
    ]:
        npc = previous_markers[number]['definition']
        assist = dict(range_metres=14, wolves=3, cast_spells=True) if number == 1004 else None
        layout.contact(number, name, npc, x, z, yaw, looks[npc], assist)
    for person in contacts:
        look = dict(looks[person['base_look']], **person['appearance'])
        layout.contact(person['marker'], person['name'], person['npc'], *person['xz'], person['yaw'], look)
    layout.put('marker', id=1202, name='Ancient tree, Elowen’s meeting point', kind='quest',
               position=layout.feet(1412, 3568), yaw_degrees=0, radius_metres=1)
    for number, name, x, z in [(1810,'Stoneford caravan crossing',3424,4674), (1811,'Stoneford freight yard',3487,4676),
                                (1812,'Greyfall Quarry shift office',3581,4718), (1813,'Greyfall Quarry pit head',3604,4726),
                                (1814,'Millhaven roadside caravan wreck',1241,3631)]:
        layout.put('marker', id=number, name=name, kind='quest', position=layout.feet(x, z),
                   yaw_degrees=0, radius_metres=1)

    layout.pack(1200, 'Millhaven western grove — level 4', WOLF, 'dangerous', 1224, 3560, 29, 30, 3, 7.)
    layout.pack(1250, 'Millhaven field margins — level 2', WOLF, 'neutral', 1350, 3620, 21, 19, 2, 5.)
    layout.pack(1251, 'Millhaven orchard — level 2', WOLF, 'neutral', 1239, 3709, 21, 16, 2, 5.)
    layout.pack(1253, 'Millhaven north pastures — level 2', WOLF, 'neutral', 1365, 3540, 32, 25, 2, 7.)
    layout.pack(1254, 'Millhaven south slopes — level 4', WOLF, 'dangerous', 1389, 3741, 33, 23, 3, 8.)
    layout.pack(1252, 'Millhaven rabbits', 'theia.wildlife.rabbit', 'standard', 1258, 3690, 35, 29, 4, 6., 35)
    layout.pack(1260, 'Freight road wolves — level 4', WOLF, 'dangerous', 2196, 4061, 35, 22, 2, 6.)
    layout.pack(1261, 'Freight road south ridge — level 4', WOLF, 'dangerous', 2863, 4215, 34, 23, 3, 8.)
    layout.pack(1300, 'Stoneford riverside — level 6', WOLF, 'veteran_neutral', 3505, 4615, 25, 20, 2, 6.)
    layout.pack(1301, 'Greyfall quarry wolves — level 9', WOLF, 'veteran_dangerous', 3626, 4726, 28, 26, 2, 8.)
    layout.pack(1303, 'Stoneford westbank — level 6', WOLF, 'veteran_neutral', 3394, 4630, 25, 20, 2, 6.)
    layout.pack(1304, 'Stoneford mill bank — level 6', WOLF, 'veteran_neutral', 3471, 4711, 33, 21, 2, 7.)
    layout.pack(1305, 'Greyfall upper ridge — level 9', WOLF, 'veteran_dangerous', 3634, 4699, 32, 24, 3, 8.)
    layout.pack(1302, 'Stoneford pine foxes', 'theia.wildlife.fox', 'standard', 3494, 4612, 24, 18, 4, 6., 45)

    for area in previous['quest_areas']:
        layout.put('quest_area', **area)

    style = dict(op='set_terrain_style', style=dict(biome='meadow', season='summer', grass_cover=True))
    layout.edits.insert(0, style)


def gameplay(reference, output, layout, people):
    """Extend the checked Millhaven gameplay snapshot with the two-town quest chain."""
    shutil.copytree(reference.parent, output)
    dialogue = read(output / 'dialogue.json')
    quest_file = output / 'quest.json'
    catalogue = read(quest_file)
    dialogue['revision'] += 1
    catalogue['revision'] += 1
    for person in people:
        npc = person['npc']
        node = dict(id=npc + '.welcome', text=person['dialogue'], choices=[])
        nodes = [node]
        if choice := person.get('choice'):
            node['choices'].append(dict(id=choice['id'], label=choice['label'], next=npc + '.response'))
            nodes.append(dict(id=npc + '.response', text=choice['response'], choices=[]))
        dialogue['contacts'].append(dict(schema=1, id=npc + '.dialogue', npc=npc,
                                        name=person['name'], start=node['id'], nodes=nodes))
    write(output / 'dialogue.json', dialogue)
    choices = {p['npc']: p['choice']['id'] for p in people if 'choice' in p}
    ns = 'theia.covenant.'
    for raw in read(CONTENT / 'quests.json')['quests']:
        identifier = ns + raw['id']
        stages = []
        for i, stage in enumerate(raw['stages']):
            stage_id = f'{identifier}.stage-{i+1}'
            objectives = []
            for npc, label in stage.get('talk', []):
                objectives.append(dict(kind='npc_interaction', id=stage_id + '.' + npc,
                                       label=label, npc=ns + npc, interaction=choices[ns + npc]))
            if count := stage.get('kill'):
                objectives.append(dict(kind='kill', id=stage_id + '.wolves', label='Defeat wolves at the quarry',
                                       creature=WOLF, required=count))
            if area := stage.get('area'):
                key, label, x, z, radius = area
                y = layout.height(x, z)
                area_id = ns + 'area.' + key
                objective = stage_id + '.reach'
                layout.put('quest_area', definition=area_id, name=label,
                           min=[x - radius, y - 4, z - radius], max=[x + radius, y + 5, z + radius],
                           map_objectives=[objective])
                objectives.append(dict(kind='reach_area', id=objective, label=label, area=area_id))
            stages.append(dict(id=stage_id, completion=dict(kind='all'), objectives=objectives,
                               next=f'{identifier}.stage-{i+2}' if i + 1 < len(raw['stages']) else None))
        prereqs = [ns + raw['prerequisite']] if 'prerequisite' in raw else []
        catalogue['quests'].append(dict(
            id=identifier, version=1, title=raw['title'], description=raw['description'],
            prerequisites=prereqs, giver=ns + raw['giver'], turn_in=ns + raw['turn_in'],
            repeat_policy='once', credit_scope='character', experience=raw['experience'],
            start_stage=stages[0]['id'], stages=stages))
    write(quest_file, catalogue)
    membership_file = output / 'combat_membership.json'
    membership = read(membership_file)
    membership['maximum_opponents'] = 48
    write(membership_file, membership)
    stats_path = output / 'stats.json'
    stats = read(stats_path)
    stats.update(maximum_health=110, health_per_level=22, health_regeneration_per_second=1)
    write(stats_path, stats)
    progress_path = output / 'progression.json'
    progress = read(progress_path)
    progress['id'] = 'theia.covenant.progression'
    progress['level_thresholds'] = [0, 100, 250, 425, 650, 900, 1200, 1550, 1950, 2400]
    write(progress_path, progress)
    area_profile = read(output / 'quest_areas.json')
    area_profile['areas'] = [
        {**{key: edit['area'][key] for key in ('name', 'min', 'max', 'map_objectives')},
         'id': edit['area']['definition']}
        for edit in layout.edits if edit['op'] == 'put_quest_area'
    ]
    write(output / 'quest_areas.json', area_profile)


def cartography(source, output, identity, layout):
    from PIL import Image, ImageDraw

    output.mkdir()
    overview = read(source / 'overview.json')
    overview['title'] = 'Covenant — Millhaven and Stoneford'
    overview['terrain_identity'] = identity
    for marker in overview['landmarks']:
        if marker['name'] == 'Millhaven':
            marker.update(xz=[1328, 3632], description='Farming village and westbound freight road.')
        if marker['name'] == 'Stoneford':
            marker.update(xz=[3484, 4678], description='Stone bridge, market and warehouse district.')
    for name, description, xz in [
        ('Stoneford stone bridge', 'The caravan crossing and approach to the freight yard.', [3440, 4668]),
        ('Greyfall Quarry', 'Stoneford’s quarry track and pit head.', [3603, 4726]),
    ]:
        overview['landmarks'].append(dict(name=name, description=description, xz=xz, major=False))
    write(output / 'overview.json', overview)
    shutil.copyfile(source / 'regions.png', output / 'regions.png')
    image = Image.open(source / 'overview.png').convert('RGBA')
    draw = ImageDraw.Draw(image)
    (x0, z0), (x1, z1) = overview['bounds']
    for edit in layout.edits:
        if edit['op'] != 'put_path':
            continue
        path = edit['path']
        points = [((x - x0) * image.width / (x1 - x0), (z - z0) * image.height / (z1 - z0))
                  for x, _, z in path['points']]
        draw.line(points, fill='#c59b58' if path['kind'] == 'road' else '#5084ad',
                  width=2 if path['name'].startswith('Millhaven to Stoneford') else 1)
    image.save(output / 'overview.png')


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('clean_zone', type=Path)
    parser.add_argument('millhaven_reference', type=Path, help='previously qualified draft containing the legacy quest bindings')
    parser.add_argument('gameplay_reference', type=Path)
    parser.add_argument('scenery_catalog', type=Path)
    parser.add_argument('output', type=Path, help='new local authoring directory')
    parser.add_argument('--map-source', type=Path, help='matching overview and region rasters')
    args = parser.parse_args()
    zone = read(args.clean_zone)
    ground = zone['imported_terrain']
    path = args.output.resolve()
    path.mkdir()
    terrain = path / 'terrain'
    identity, tiles = terrain_with_river(Path(ground['package']), terrain)
    ground.update(package=str(terrain), identity=identity)
    ground['regions']['map']['terrain_identity'] = identity
    zone['name'] = 'Covenant — Millhaven and Stoneford'
    write(path / 'base.zone.json', zone)
    layout = Layout(surface_sampler(terrain), read(args.scenery_catalog))
    people = read(CONTENT / 'contacts.json')
    author(layout, read(args.millhaven_reference), people)
    gameplay(args.gameplay_reference, path / 'gameplay', layout, people)
    if args.map_source:
        cartography(args.map_source, path / 'map', identity, layout)
    with (path / 'settlements.commands.jsonl').open('x') as stream:
        for i in range(0, len(layout.edits), 350):
            stream.write(json.dumps(dict(command='apply', expected_revision=i // 350,
                                         edits=layout.edits[i:i + 350]), separators=(',', ':')) + '\n')
    write(path / 'preparation.json', dict(edited_terrain_tiles=tiles, count=len(layout.edits)))


if __name__ == '__main__':
    main()
