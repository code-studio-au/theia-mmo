"""Tidehold's first harbour district and the Q030/Q035 regional scenery export."""
import hashlib
import json
import math
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile

from PIL import Image, ImageDraw

from covenant_capital import KINGDOM
from covenant_models import KEYS
from covenant_streets import Streets, shift


# 93031–93199 belong to the Archive Steps. The exporter keeps R9's prototype
# placements intact and moves both districts' extra instances to its layer.
FIRST = 93031
HARBOUR = 93200
LIMIT = 96000
DECK = 1.20
SEA = .77
CONTACTS = dict(office=[2346, 4523], corven=[2334, 4533],
                delegates=[2324, 4523], quay=[2308, 4531])


def _replace(path, data):
    # A staged build may have hard links back to the source package.
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        stream.write(data)
    temporary = Path(stream.name)
    temporary.chmod(0o644)
    temporary.replace(path)


def finish(zone, output):
    """Spill the staged editor rows into the copy of the hashed R9 layer."""
    root = Path(output) / 'scenery'
    catalog = json.loads((root / 'catalog.json').read_bytes())
    binding = catalog['regional_layer']
    filename = binding['sha256'] + '.layer.json'
    if filename != binding['file'] or Path(filename).name != filename:
        raise ValueError('Unexpected regional layer path')
    source = (root / filename).read_bytes()
    if len(source) != binding['bytes'] or hashlib.sha256(source).hexdigest() != binding['sha256']:
        raise ValueError('Regional layer failed source verification')
    layer = json.loads(source)
    if (layer['schema'] != 1 or layer['origin'] != zone['origin']
            or layer['terrain_identity'] != zone['imported_terrain']['identity']):
        raise ValueError('Regional layer and terrain binding differ')

    def local(position):
        return [round(p-o, 5) for p, o in zip(position, zone['origin'], strict=True)]

    def staged(row):
        return FIRST <= row['id'] < LIMIT

    slots = {key: index for index, key in enumerate(layer['assets'])}
    retained = {key: [row for row in zone[key] if not staged(row)]
                for key in ('scenery', 'objects')}
    placed = {row['asset'] for row in retained['scenery']}
    # These cosmetic rocks and shrubs straddled the final bend. The old
    # route, trees and collision stay intact. Only clear the new road cut
    # in the staged build and leave a Passage-only export untouched.
    if any(path['id'] == HARBOUR for path in zone['paths']):
        cleared = {slots[a['id']] for a in catalog['assets']
                   if a['name'] in {'Rock cliff 03', 'Rock chunk 03', 'Rock Small 01',
                                    'Plant Bush 01', 'Plant Bush 03'}
                   and a['collision']['kind'] == 'decorative'}
        x0, _, z0 = zone['origin']
        layer['instances'] = [r for r in layer['instances'] if not (
            r[0] in cleared and 2469 < x0+r[1] < 2482 and 4453 < z0+r[3] < 4471)]
    for row in filter(staged, zone['scenery']):
        key = row['asset']
        if key not in slots or key not in placed:
            raise ValueError(f'Unbound regional prototype {key}')
        layer['instances'].append([slots[key], *local(row['position']),
                                   row['yaw_degrees'], row['scale']])
    for row in filter(staged, zone['objects']):
        if row['primitive'] != 'box':
            raise ValueError('Campaign scenery requires explicit box collision')
        pose = row['pose']
        angle = math.radians(pose['yaw_degrees']) / 2
        rotation = pose.get('rotation', [0, math.sin(angle), 0, math.cos(angle)])
        layer['objects'].append(dict(kind='box', center=local(pose['position']),
                                     rotation=rotation, size=pose['size']))
    if len(layer['instances']) > 375000 or len(layer['objects']) + len(retained['objects']) > 4096:
        raise ValueError('Campaign scenery exceeds the regional budget')
    payload = json.dumps(layer, separators=(',', ':'), allow_nan=False).encode()
    if len(payload) > 32 * 1024 * 1024:
        raise ValueError('Campaign regional layer too large')
    digest = hashlib.sha256(payload).hexdigest()
    name = digest + '.layer.json'
    binding.update(file=name, bytes=len(payload), sha256=digest)
    _replace(root / name, payload)
    _replace(root / 'catalog.json', json.dumps(catalog, sort_keys=True).encode())
    if name != filename:
        (root / filename).unlink()
    zone.update(retained)


# Surveyed between existing trunks, boulders and population homes, beginning
# at a control point on the fourth section of the Millhaven freight road.
APPROACH = [
    (2360, 4056), (2364, 4070), (2354, 4088), (2360, 4118), (2348, 4144),
    (2338, 4172), (2314, 4192), (2292, 4214), (2276, 4238), (2292, 4258),
    (2318, 4276), (2328, 4306), (2338, 4334), (2352, 4360), (2372, 4384),
    (2390, 4402), (2418, 4416), (2442, 4436), (2452, 4441), (2465, 4440),
    (2475, 4456), (2480, 4465), (2482, 4478), (2473, 4496), (2475, 4528), (2473, 4528),
]
LOW, HIGH, AXIS = 2366, 2473, 4528


def _causeway(scene):
    put = scene.put
    # Stone paving follows the unchanged soil. Use smaller stones as the
    # freight spur turns down the escarpment. The existing trees stay rooted.
    for i, ((x, z), (u, v)) in enumerate(zip(APPROACH, APPROACH[1:])):
        yaw = math.degrees(math.atan2(u-x, v-z))
        scale = .67 if i >= 17 else 1.05
        count = math.ceil(math.hypot(u-x, v-z) / (2.55 * scale))
        for j in range(count):
            a, b = x+(u-x)*j/count, z+(v-z)*j/count
            put('setts', a, b, yaw+180*(j % 2), scale, sink=.315*scale)
        if i % 2 == 0 and i < len(APPROACH)-2:
            a, b = shift(x, z, yaw, 2.05*(1 if i % 4 else -1), 0)
            put('lamp', a, b, yaw+90*(1 if i % 4 else -1), sink=.28)
    put('sign', 2363.8, 4060, 81, 1.16, sink=.34)
    put('sign', 2477.5, 4525, 40, sink=.34)

    # This inlet has a cliff in the last 30 vertical metres. A timber stair
    # on stone piers crosses it. The player follows one smooth, pitched box,
    # without having to step up hundreds of individual tread colliders.
    run = HIGH - LOW
    rise = scene.ground(HIGH, AXIS) - .12 - DECK
    pitch = math.atan2(rise, run)

    def height(x):
        return DECK + (x-LOW)*rise/run

    def slope_box(z, width, thickness, offset):
        scene.layer['objects'].append(dict(
            kind='box', size=[math.hypot(run, rise), thickness, width],
            center=[(HIGH+LOW)/2-scene.x0-offset*math.sin(pitch),
                    DECK+rise/2+offset*math.cos(pitch), z-scene.z0],
            rotation=[0, 0, math.sin(pitch/2), math.cos(pitch/2)]))

    slope_box(AXIS, 5.3, .36, -.18)
    steps = 320
    for i in range(steps):
        x = LOW + run*(i+.5)/steps
        put('bracket', x, AXIS, 180*(i % 2), 2.14, level=height(x)-.256)
    for side in (-1, 1):
        z = AXIS + side*2.49
        slope_box(z, .28, 1.12, .53)
        for i in range(44):
            x = LOW + run*(i+.5)/44
            put('picket', x, z, 0, .989, level=height(x)-.24)
            if i % 5 == 0:
                put('lamp', x, z, 90*side, level=height(x)-.26)
        # Build paired stepped retaining walls. Bury each course into the
        # next one and carry it below the waterline only where necessary.
        for i in range(40):
            x = LOW + 1.25 + 2.5*i
            top = height(x)-.51
            while top > max(.04, scene.ground(x, z)-3):
                put('ashlar', x, z, 180 if side < 0 else 0, .50, level=top-2.5)
                top -= 2.5
            if height(x) > .55:
                scene.box('pier wall', x, z, 0, 2.5, height(x)-.5, .25, -.04)

    points = [[x, round(scene.ground(x, z), 5), z] for x, z in APPROACH]
    points += [[x, round(height(x), 5), AXIS] for x in range(LOW+100, LOW-1, -10)]
    points += [[x, DECK, AXIS] for x in (2356, 2346, 2334, 2324, 2308, 2290)]
    return dict(id=HARBOUR, name='Tidehold harbour road', kind='road',
                width_metres=3.2, points=points)


def _quays(scene):
    put = scene.put
    # A sheltered basin. Use the same palette and water material as
    # Stoneford's art, just above the existing level-zero tidal flats.
    for x in range(1896, 2496, 100):
        for z in range(4278, 4779, 100):
            if scene.ground(x, z) < .1 or x >= 2196:
                put('water', x, z, 0, 20, level=SEA)

    # Continuous timber wharf, 16 m square bays. The pirate dock prefab
    # has an irregular outline, so reserve it for independent boat landings.
    for z, start in [(4512, 2318), (4528, 2286), (4544, 2318)]:
        for i in range(start, LOW):
            put('bracket', i+.5, z, 0, 6.4, level=DECK-.77)
        scene.box('boardwalk', (start+LOW)/2, z, 0, LOW-start, .42, 16, DECK-.42)
    for side in (-1, 1):
        z = AXIS + 16*side
        # Finger piers with a channel between the berths and the public quay.
        for i in range(96):
            put('bracket', 2288+(i+.5)*.3125, z, 0, 2, level=DECK-.24)
        scene.box('pier', 2303, z, 0, 30, .24, 5, DECK-.24)
        for x in (2290, 2297, 2304, 2311):
            for edge in (-2.3, 2.3):
                put('post', x, z+edge, 0, .85, level=DECK-.95)
            if x in (2290, 2304):
                put('lamp', x, z-2.25*side, 45, level=DECK-.24)
        put('boathouse', 2313, z+7.4*side, 90, 1.03, level=SEA+.05, solid=True)
        put('jetty', 2303, z+5.1*side, 0, .86, level=DECK-.14)
        put('skiff', 2296, z+4.8*side, 86+side*7, 1.25, level=SEA-.14, solid=True)
        put('skiff', 2309, z-4.5*side, 90+side*3, 1.12, level=SEA-.14, solid=True)
        put('skiff', 2284, z, side*11, 1.35, level=SEA-.18, solid=True)
        for x in (2287, 2296, 2305, 2314):
            put('post', x, AXIS+7.7*side, 0, 1.2, level=DECK-1.12)
        for i in range(19):
            x = 2318+1.25+2.5*i
            put('picket', x, AXIS+23.74*side, 0, 1.01, level=DECK)
        scene.box('pier rail', 2341.75, AXIS+23.74*side, 0, 47.5, 1.3, .2, DECK)
    # The tidal flats remain shallow terrain. Steps at the tips of all
    # three piers let a player who wades in climb back onto the wharf.
    for z in (4512, 4528, 4544):
        start = 2286 if z == AXIS else 2288
        for step in range(5):
            height = DECK - .2*(step+1)
            x = start - .6*(step+.5)
            scene.box('slipway', x, z, 0, .6, .28, 5, height-.28)
            for edge in (-.15, .15):
                put('bracket', x+edge, z, 0, 2., level=height-.24)
    for side in (-1, 1):
        # A double row of fenders below the quay edge and a low handrail.
        for x in (2294, 2310):
            z = AXIS + side*7.92
            put('bracket', x, z, 90, 6.4, level=.04)
            for i in range(6):
                put('picket', x-6.25+i*2.5, z, 0, 1.01, level=DECK-.34)
            scene.box('fender', x, z, 0, 15, 1., .22, DECK)
        # Basalt and scrub break up the exposed cut where the inlet meets
        # the old cliff. No alteration to the shoreline heights or navmesh.
        for i in range(12):
            x = 2254 + 14*i
            z = (4482 if i < 10 else 4494) if side < 0 else (4576 if i < 9 else 4563)
            size = .6 + .25*(i % 3)
            put('basalt', x, z, 175+9*(i % 4), size, level=-2)
            scene.box('basalt', x, z, 0, 13*size, 14*size, 4.4*size, -.2)
            u, v = x-3.2 + 1.6*math.sin(i*2.1), z-(5.5+i%4)*side
            if (i+side) % 4:
                put('mangrove', u, v, 41*i, 1.05+.18*(i % 3), level=-.28)
            for j in range(3):
                put('reed', u+j*1.6, v-(j%2)*side, 31*j, .65, level=.24)
    put('skiff', 2271, 4531, -56, 1.38, level=SEA-.16, solid=True)


def _offices(scene):
    def put(name, x, z, yaw=0, size=1., **options):
        return scene.put(KINGDOM.get(name, name), x, z, yaw, size,
                         level=options.pop('level', DECK), **options)

    def mast(x, z):
        for index in range(3):
            put('post', x, z, level=DECK-.12+index*1.59)
        put('lantern', x, z, level=DECK+4.72)

    # The street opens onto the High Ruler's office and a facing briefing
    # hall. Keep the public desks separate from the closed building proxies.
    put('hall', 2345, 4511.8, 0, 1.06, solid=True)
    put('inn', 2336, 4544, 180, 1.04, solid=True)
    put('tower', 2360, 4510, 0, .97, solid=True)
    put('watch', 2360, 4546, 180, 1.1, solid=True)
    put('store', 2349, 4546, 180, 1.03, solid=True)
    put('dormer', 2324, 4546, 180, .98, solid=True)
    put('turret', 2331, 4510, 0, 1.15, solid=True)
    put('spire', 2323, 4511, 90, 1.32, solid=True)
    for x in (2322, 2330, 2338, 2354, 2362):
        for z in (4518, 4538):
            put('lamp', x, z, 0 if z > AXIS else 180, 1.14, sink=.26)
    for x, z in ((2346, 4520.5), (2324, 4520.5), (2334, 4535.5)):
        yaw = 180 if z > AXIS else 0
        top = put('table', x, z, yaw, 1.3, solid=True)
        put('books', x-.84, z, 90, level=top)
        put('map', x, z, 6, level=top)
        put('lantern', x+1, z, -4, level=top)
    for x, z in ((2340, 4518), (2352, 4518), (2331, 4536), (2337, 4536)):
        mast(x, z)
        put('standard', x, z+(.22 if z < AXIS else -.22), 0, .48, sink=-.39)
    for x in (2358, 2340, 2318, 2298):
        # Paired banner masts frame the walk from the landing to registration.
        for side in (-1, 1):
            mast(x, AXIS+side*4.9)
        put('pennants', x, AXIS, 90, .98, level=DECK+4.05)
    for i in range(31):
        put('setts', 2288.5+i*2.5, AXIS, 90+180*(i%2), 1.07, level=DECK-.30)
    put('stall', 2351, 4522, 90, .82, solid=True)
    put('stall', 2303, 4522, 90, .91, solid=True)
    put('firewood', 2290, 4533, 4, solid=True)
    put('board', 2356, 4521, -12, solid=True)
    put('bell', 2302, 4534, 0, .91, sink=.44, solid=True)
    put('counter', 2323, 4538, 180, .96, solid=True)
    put('hitch', 2361, 4536, 90, sink=.38)
    put('coach', 2357, 4540, 63, .98, solid=True)
    put('marketcart', 2353, 4536, -56, solid=True)
    put('seat', 2329, 4519, 0, solid=True)
    put('handcart', 2316, 4522, 71, solid=True)
    put('dryingrack', 2316, 4534, -12, solid=True)
    put('workbench', 2311, 4534, 180, solid=True)
    put('grainbags', 2307, 4521.9, 10, solid=True)
    for x, z, angle in ((2300, 4522, 8), (2311, 4522, -6), (2350, 4540, 10),
                        (2344, 4538, -8), (2296, 4534, 15), (2359, 4518, 3)):
        lid = put('bin', x, z, angle, 1.28, solid=True)
        put('bin', x, z, -angle, 1.03, level=lid)
        put('cask', x+1.24, z, angle, solid=True)
        put('tub', x-.94, z+.68, -angle)
    for x in (2288, 2297, 2306):
        put('lamp', x, 4521, 180, sink=.22)
        put('lamp', x, 4535, 0, sink=.22)


def _chart(output, road, scene):
    """Carry the route and wharves onto both of the four-metre charts."""
    root = Path(output) / 'map'
    data = json.loads((root / 'overview.json').read_bytes())
    data['landmarks'].append(dict(
        name='Tidehold', major=True, xz=CONTACTS['office'],
        description='Take the harbour road south from the freight route. '
                    'The registrar and Covenant delegates work beside the quays.'))
    for name in ('local', 'overview'):
        path = root / f'{name}.png'
        with Image.open(path) as png:
            if png.size != (1824, 2048):
                raise ValueError('Unexpected Seven Roads chart dimensions')
            image = png.convert('RGB')
        pen = ImageDraw.Draw(image, 'RGBA')
        for label, x, z, yaw, w, d, _, _ in scene.solids:
            deck = label in ('boardwalk', 'pier')
            if not deck and min(w, d) < 2.3:
                continue
            corners = [shift(x, z, yaw, u*w, v*d) for u, v in
                       ((-1, -1), (-1, 1), (1, 1), (1, -1))]
            pen.polygon([(u/4, v/4) for u, v in corners],
                        fill=(161, 126, 81) if deck else (74, 53, 39))
        points = [(round(x/4), round(z/4)) for x, _, z in road['points']]
        colours = ([(3, (106, 73, 47, 165)), (1, (244, 199, 129))] if name == 'local'
                   else [(5, (72, 52, 38, 230)), (3, (231, 166, 79)), (1, (255, 223, 142))])
        for width, ink in colours:
            pen.line(points, ink, width, joint='curve')
        buf = BytesIO()
        image.convert('RGBA').save(buf, format='PNG')
        payload = buf.getvalue()
        if len(payload) > 8 * 1024 ** 2:
            raise ValueError('Harbour chart exceeds the client budget')
        if name == 'local':
            data['local_chart_sha256'] = list(hashlib.sha256(payload).digest())
        _replace(path, payload)
    _replace(root / 'overview.json', json.dumps(data, sort_keys=True).encode())


def install(zone, surface, realm, *, output=None):
    """Stage the harbour on an R9 copy without grading the imported terrain."""
    if any(HARBOUR <= row['id'] < LIMIT for key in ('objects', 'scenery', 'paths')
           for row in zone[key]):
        raise ValueError('Tidehold authoring IDs already in use')
    assets = json.loads((Path(realm) / 'scenery/catalog.json').read_bytes())['assets']
    prefabs = {Path(asset['source']['prefab']).stem: asset for asset in assets}
    models = {key: prefabs[stem] for key in (KEYS | KINGDOM).values()
              if (stem := key.split('/')[-1]) in prefabs}
    models['water'] = prefabs['SM_River_Plane_01']
    models['basalt'] = prefabs['SM_Env_Cliff_Basalt_01']
    scene = Streets(zone, surface, models)
    road = _causeway(scene)
    _quays(scene)
    _offices(scene)
    rows, boxes = [], []
    for key, (_, px, y, pz, yaw, scale), _, _ in scene.entries:
        asset = models[key]
        rows.append(dict(id=HARBOUR+1+len(rows), name=asset['name'], asset=asset['id'],
                         position=[px+scene.x0, y, pz+scene.z0], yaw_degrees=yaw, scale=scale))
    for body in scene.layer['objects']:
        pose = dict(position=[a+b for a, b in zip(body['center'], zone['origin'])],
                    yaw_degrees=0, rotation=body['rotation'], size=body['size'])
        boxes.append(dict(id=HARBOUR+1+len(rows)+len(boxes), name='Harbour',
                          primitive='box', pose=pose))
    if HARBOUR + len(rows) + len(boxes) >= LIMIT:
        raise ValueError(f'Tidehold authoring IDs exhausted ({len(rows)} + {len(boxes)})')
    if output is not None:
        if (Path(output) / 'map').resolve() == (Path(realm) / 'map').resolve():
            raise ValueError('Tidehold requires a copy of the source charts')
        _chart(output, road, scene)
    zone['paths'].append(road)
    zone['scenery'].extend(rows)
    zone['objects'].extend(boxes)
    return {key: list(value) for key, value in CONTACTS.items()}
