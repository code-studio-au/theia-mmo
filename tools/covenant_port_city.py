"""Tidehold, the eastern harbour of the Covenant.

The survey origin is the point where the west road meets the quay. The
realm exporter supplies the graded shoreline, sea and four campaign contacts.
Keep these placements separate from the seven-zone campaign package.
"""
import json
import math
from hashlib import sha256
from pathlib import Path
from random import Random
from subprocess import run
from tempfile import TemporaryDirectory

from covenant_library import DOWNLOADS, LOCAL, ROOT, read, write
from covenant_models import KEYS, lookup, stage
from covenant_royal_city import City
from covenant_seats import gate, spire
from covenant_streets import shift


ENTRY = (-540, 0)
CONTACTS = dict(office=(-222, 6), corven=(-208, -9), delegates=(-188, 6), quay=(-8, -6))
DECK, SEA = 1.20, .77
CACHE = LOCAL / 'port-fleet'
PYTHON = ROOT / 'build/blender-tools/bin/python'
SHIPS = {
    'flagship': 'Veh_Boat_Warship_01_Hull',
    'merchantman': 'Veh_Veh_Boat_Large_01_Hull',
    'cutter': 'Veh_Boat_Medium_01_Hull',
}
FLEET = {key: 'fleet/SM_' + name for key, name in {
    **SHIPS, 'crane': 'Prop_Crane_01', 'anchor': 'Prop_Anchor_01',
    'rack': 'Prop_FishRack_01', 'catch': 'Prop_Fishing_Crate_01',
    'cannon': 'Prop_Cannon_01', 'wheel': 'Prop_ShipWheel_01',
    'hawser': 'Prop_Rope_Fence_01',
}.items()}
BOATS = dict(trawler='north/SM_Veh_FishingBoat_01', net='north/SM_Prop_Net_01',
             oar='pirate/SM_Prop_Rowboat_Oar_01')


def _rig(doc, binary, source, directory):
    """Restore the active FBX rest meshes, retaining the exported UVs and normals.

    The older ships store sails under masts under the hull. The exported
    vertices have the Unity offsets applied again, in one case displacing a
    sail by 60 m. Verify the entire parent transform chain per vertex before
    undoing that translation. Inactive furled variants share the same spars.
    """
    import bpy
    import numpy as np
    from mathutils.kdtree import KDTree
    from static_geometry import accessor
    from unity_scene import records

    tree = records(directory / source['prefab'])
    offsets = {}
    for part in tree.values():
        if part['kind'] != 4:
            continue
        f = part['fields']
        obj = tree[f['m_GameObject']['fileID']]['fields']
        if not obj['m_IsActive']:
            continue
        offset = np.zeros(3)
        while f:
            if f['m_LocalScale'] != dict(x=1, y=1, z=1) or f['m_LocalRotation'] != dict(x=0, y=0, z=0, w=1):
                raise ValueError('Ship no longer uses translation-only rigging')
            x, y, z = (f['m_LocalPosition'][a] for a in 'xyz')
            offset += [-x, y, z]
            parent = f['m_Father']['fileID']
            f = tree[parent]['fields'] if parent else None
        offsets[obj['m_Name']] = offset
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(directory / source['model']), use_anim=False, use_custom_props=False)
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH' and obj.name in offsets]
    index = KDTree(sum(len(obj.data.vertices) for obj in meshes))
    points = []
    for obj in meshes:
        for vertex in obj.data.vertices:
            x, y, z = obj.matrix_world @ vertex.co
            point = np.array([x, z, -y]) * 100
            index.insert(point + offsets[obj.name], len(points))
            points.append(point)
    index.balance()
    error = 0.
    for n in {p['attributes']['POSITION'] for p in doc['meshes'][0]['primitives']}:
        for position in accessor(doc, binary, n):
            _, i, distance = index.find(position)
            if distance > .0001:
                raise ValueError(f'Unmatched ship vertex {position} in {source["model"]}')
            position[:] = points[i]
            error = max(error, distance)
    source['fbx_rest_position_error'] = error


def _prepare():
    """Run under the existing headless importer. Only the fleet cache is written."""
    import numpy as np
    from add_terrain_house import write_glb
    from covenant_landmarks import bounds, checked_source, validate_rig
    from static_geometry import accessor
    from unity_package import extract_selected

    pack, = [p for p in read(LOCAL / 'packages.json') if '/Pirates Pack/' in p['package']]
    digest = pack['sha256']
    index = read(LOCAL / 'packages' / (digest + '.json'))
    prefabs = {Path(p).stem: e['guid'] for p, e in index.items() if p.endswith('.prefab')}
    ids = {name: prefabs[Path(key).name] for name, key in FLEET.items()}
    directory = CACHE / 'converted' / digest
    missing = [guid for guid in ids.values() if not (directory / guid / 'catalog.json').is_file()]
    if missing:
        run([PYTHON, ROOT / 'tools/browse_synty_packs.py', 'convert', DOWNLOADS / pack['package'], CACHE],
            check=True, text=True, input=json.dumps(dict(archive_hash=digest, pack=pack['package'], ids=missing)))
    models = {}
    for name, guid in ids.items():
        folder = directory / guid
        item, = read(folder / 'catalog.json')['assets']
        source = item['source']
        if source['archive_sha256'] != digest or source['prefab_guid'] != guid:
            raise ValueError(f'Unexpected source for {name}')
        models[name] = dict(item, root=str(folder.relative_to(ROOT)))
    files = {models[name]['source'][key] for name in SHIPS for key in ('prefab', 'model')}
    with TemporaryDirectory(dir=CACHE) as tmp:
        work = Path(tmp)
        extract_selected(DOWNLOADS / pack['package'], work / 'rigs', sorted(files), verified_index=(digest, index))
        for name, item in models.items():
            doc, raw = checked_source(name, item)
            binary = bytearray(raw)
            parts = doc['meshes'][0]['primitives']
            source = item['source']
            if name in SHIPS:
                _rig(doc, binary, source, work / 'rigs')
                validate_rig(name, np.concatenate([
                    accessor(doc, binary, p['attributes']['POSITION'])[accessor(doc, binary, p['indices']).reshape(-1, 3)]
                    for p in parts]))
            else:
                if item['bounds'][1][1] > .2:
                    raise ValueError(f'Recheck centimetre scale of {name}')
                for n in {p['attributes']['POSITION'] for p in parts}:
                    accessor(doc, binary, n)[:] *= 100
                source['authoring_scale'] = 100
            file = work / 'model.glb'
            item['bounds'] = bounds(doc, binary)
            write_glb(doc, binary, file)
            source['before_landmark_repair_sha256'] = item['sha256']
            key = sha256(file.read_bytes()).hexdigest()
            item.update(root=str(CACHE.relative_to(ROOT)), bytes=file.stat().st_size, sha256=key, file=key + '.glb')
            file.replace(CACHE / item['file'])
    write(CACHE / 'fleet.json', {FLEET[k]: item for k, item in models.items()})


def extras():
    cache = CACHE / 'fleet.json'
    if not cache.exists() or set(read(cache)) != set(FLEET.values()):
        run([PYTHON, Path(__file__).resolve(), '--prepare-fleet'], check=True)
    models = lookup()
    keys = [KEYS[k] for k in ('passage', 'bastion', 'crown')]
    return read(cache) | {key: models[key] for key in [*keys, *BOATS.values()]}


def stage_extras(directory):
    """Use the same material checks, source hashes and atlas limits as Seven Roads."""
    return {key: stage(key, model, directory)[0] for key, model in extras().items()}


class Port(City):
    """All the distances below are in metres east and south of the quay."""

    def put(self, name, x, z, yaw=0, scale=1., **kwargs):
        model = FLEET.get(name, BOATS.get(name, name))
        return super().put(model, x, z, yaw, scale, **kwargs)

    def person(self, slug, name, x, z, role, text):
        super().person('s1-' + slug, name, x, z, role, text)

    def box(self, name, x, z, yaw, width, height, depth, base=None):
        # Divide long decks and parapets at the editor's 128 m limit.
        nx, nz = math.ceil(width/128), math.ceil(depth/128)
        w, d = width/nx, depth/nz
        for i in range(nx):
            for j in range(nz):
                centre = shift(x, z, yaw, w*(i+.5)-width/2, d*(j+.5)-depth/2)
                super().box(name, *centre, yaw, w, height, d, base)

    def lit(self, x, z, height, power=38500, reach=7):
        a, b = self.xy(x, z)
        self.r.light(a, height, b, power, reach)

    def lantern(self, x, z, yaw=0, size=1.25, light=False):
        top = self.put('lamp', x, z, yaw, size, level=DECK-size*.24)
        if light:
            self.lit(x, z, top-.5*size)

    def bed(self, name, x, z, scale=1., palette=('grasses', 'rose', 'posy', 'aster')):
        self.tree(name, x, z, scale)
        self.r.knot(*self.xy(x, z), 7, palette, min(3, 1.6*scale))

    def supplies(self, x, z, yaw, kind):
        self.r.stock(*self.xy(x, z), yaw, kind)

    def loft(self, x, z, scale, *, base=DECK):
        y = self.put('bastion', x, z, 0, scale, level=base-.09)
        self.put('crown', x, z, 0, scale, level=y-.08)
        self.box('round tower', x, z, 0, scale*3.22, y-base, scale*3.22, base-.14)

    def district_roads(self):
        # Keep the floor of the Hall level with the paved quay. A mounted
        # column can go straight through either portal to reach the fleet.
        main = self.line([ENTRY, (-472, 0), (-264, 0), (-205, 0), (-70, 0), (-14, 0), (0, 0)])
        self.data['roads'].append(('Avenue of the Covenant', main, 12))
        self.r.path(main, 15, 'rock', .95)
        for i in range(54):
            x = -535 + i*10
            if not -250 < x < -160:
                self.put('flagstone', x, 0, 90*(i % 4), 2, sink=.508)
            if x < -260 or -160 < x < -10:
                for side in (-1, 1):
                    self.put('setts', x, side*6, 90, 1.25, sink=.41)
                    if i % 3 and x not in (-445, -75, -475):
                        self.lantern(x, side*8, 90-90*side, 1.65, i % 2 == 0)
        for x in (-513, -420, -381, -319, -280, -133, -90, -38):
            self.r.bunting(*self.xy(x, 0), 90, 1.82)
        for x, name, limit, width in [
                (-444, 'Rampart Walk', 274, 5), (-264, 'Gate to Gate', 335, 10),
                (-70, 'The Long Exchange', 274, 7), (-14, 'Harbour Front', 289, 8)]:
            self.road(name, width, [(x, -limit), (x, 0), (x, limit)])
        for z, name, width in [
                (-274, 'Calipers Lane', 5), (-170, 'The Shipwrights Road', 7),
                (-76, 'Road of Petitions', 7), (76, 'Embassy Walk', 7),
                (170, 'The Salt Road', 7), (274, 'Netmakers Lane', 5)]:
            self.road(name, width, [(-444, z), (-264, z), (-70, z), (-14, z)])
        for side, west, east, lane in [(-1, 'Chroniclers Walk', 'Bellows Street', 'Letter Row'),
                                      (1, 'Heartlands Mews', 'The Green Arcade', 'Coopers Street')]:
            for x, name in ((-354, west), (-166, east)):
                self.road(name, 6, [(x, side*76), (x, side*170), (x, side*274)])
            self.road(lane, 5, [(-444, 43*side), (-352, 43*side), (-264, 43*side)])
            self.road('North Cloister' if side < 0 else 'South Cloister', 5,
                      [(-264, 49*side), (-205, 49*side), (-70, 49*side)])
            self.road('North Court' if side < 0 else 'South Court', 5,
                      [(-205, 30*side), (-205, 49*side), (-205, 76*side)])
            for x in (-444, -354, -264, -166, -70, -14):
                for z in (76, 170, 274):
                    self.r.paint(*self.xy(x, side*z), 15, 'rock', .91)
                    self.put('rosette', x, side*z, 45, 1.37, sink=.37)
                    self.lantern(x+5.2, side*(z+5.2), -45, light=x in (-264, -70, -14))
        self.walk('Embassy procession', ENTRY, (-472, 0), (-264, 0), (-205, 0), (-70, 0), (-8, 0))
        self.walk('Harbour front', (-14, -290), (-14, 0), (-14, 290))
        self.walk('Allied gates', (-264, -334), (-264, 0), (-264, 334))

    def defences(self):
        # Twin bell towers stand over the west road. The two side gates open
        # onto the shipwrights' road and the woodland quarter respectively.
        self.gatehouse(-472, 0, 270, 4.8)
        self.mark('Gate of Embassies', -481, 0,
                  'The western bell announces arriving delegations. Freight carts wait in the two inspection yards.')
        for side in (-1, 1):
            self.wall(-472, 157*side, 90, 290, 12)
            self.gatehouse(-264, 300*side, 90-90*side, 3.8)
            self.wall(-373, 300*side, 0, 198, 11)
            self.wall(-135, 300*side, 0, 238, 11)
            for n, z in enumerate((58, 117, 178, 237, 300)):
                self.loft(-472, z*side, 3.14 if n % 2 else 2.73)
            for i, x in enumerate((-415, -358, -305, -218, -154, -86)):
                self.loft(x, 300*side, 2.52 + .65*(i % 2))
            spire(self, -20, 300*side, 3.98, 3, True)
            for x in (-494, -454):
                self.statue('champion', x, side*9, -90, 2.18)
            self.person('gate-n' if side < 0 else 'gate-s',
                        'Gate Warden Kalla' if side < 0 else 'Gate Warden Renn',
                        -478, side*4, 'guard', 'The high doors lead through the council hall. Follow the paving to the harbour.')
            self.houses([('shelter', -513, 26*side, 90-90*side, 1.65),
                        ('tower', -486, 36*side, -90, 1.24),
                        ('barn', -511, 54*side, 90-90*side, 1.47)])
            self.put('coach', -496, side*18, 90-7*side, 1.14, solid=True)
            self.put('hitch', -513, side*15, 90, 1.51)
            self.supplies(-506, side*36, 0, 'grain')
            for x in (-520, -500, -482):
                for z in (88, 151, 222, 280):
                    self.bed('oak' if x == -520 else 'beech', x+side*(z % 7), side*(z+(x % 18)), 1.35)
                    self.bed('lime', x, side*(z+29), 1.16)
            for i, z in enumerate((99, 132, 167, 192, 228, 255, 290)):
                self.put('boulder', -509+13*math.cos(i), z*side, i*47, 1.56, sink=2, solid='rock')

    def council(self):
        # Six by four bays. Ground floors sit five centimetres over the
        # street. Clerestories, hip corners and the bell stage are visible
        # from the ends of the avenue as well as from the sea.
        floor, eaves = DECK+.05, DECK+15
        # Paint through the full floor plate so grass does not grow up through
        # the lateral galleries or the spaces between the speaking tables.
        for x in range(-248, -160, 12):
            for z in range(-26, 27, 10):
                self.r.paint(*self.xy(x, z), 19, 'rock', 1)
        for i in range(6):
            x = -242.5+15*i
            for j in range(4):
                z = -22.5+15*j
                self.put('flagstone', x, z, 0, 3, sink=.79)
                self.put('ridge', x, z, 0, 3, level=eaves-.79)
                if i in (0, 5) and j in (0, 3):
                    yaw = (270 if i == 0 else 180) if j == 0 else (0 if i == 0 else 90)
                    self.put('hip', x, z, yaw, 3, level=eaves)
                elif i in (0, 5) or j in (0, 3):
                    yaw = (270 if i == 0 else 90) if i in (0, 5) else (180 if j == 0 else 0)
                    self.put('pitch', x, z, yaw, 3, level=eaves)
                else:
                    self.put('ridge', x, z, 0, 3, level=eaves+14.20)
        self.box('chamber ceiling', -205, 0, 0, 90, .81, 60, eaves-.79)
        # An open belfry above the crossing, visible over the roofs of
        # both aisles. The bell and its supports sit on the ridge deck.
        for i in range(4):
            x, z = shift(-205, 0, 90*i, 0, 7.5)
            self.put('passage', x, z, 90*i, 3, level=eaves+14.94)
        self.put('bell', -205, 0, 0, 1.78, level=eaves+15)
        self.put('ridge', -205, 0, 0, 3, level=eaves+29.18)
        self.put('finial', -205, 0, 0, 5.09, level=eaves+29.93)
        for side in (-1, 1):
            x = -205+45*side
            gate(self, x, 0, side*90, s=3.76, pillar=1.53, depth=2.02)
            for sign in (-1, 1):
                self.wall(x, 20*sign, side*90, 20, 15, window=True, parapet=False)
                spire(self, x, 30*sign, 3.76, 3, True)
                self.put('banner', x+4*side, 7*sign, 90*side, 3.2, sink=-6)
                self.statue('lion', x+6*side, 7*sign, 90*side, 2.4)
            for x in (-231.25, -178.75):
                for a in (-1, 1):
                    self.put('tracery', x+a*9.375, side*30, 90-90*side, 3.75, sink=3.77)
                self.box('chamber windows', x, side*30, 0, 37.5, 15, 1.96)
            self.put('passage', -205, 30*side, 90-90*side, 3, sink=.03)
            for x in (-211.2, -198.8):
                self.box('aisle post', x, side*30, 0, 2.4, 15, 2.7)
                self.put('banner', x, side*31.91, 90-90*side, 2.65, sink=-6)
            self.box('aisle arch', -205, 30*side, 0, 15, 6, 2.66, DECK+9)
            for x in (-233, -219, -191, -177):
                self.put('column', x, 14*side, 0, 3, solid=(.81, .81))
                self.put('banner', x, 11.62*side, 90+90*side, 2.38, sink=-6.8)
            for x in (-238, -205, -172):
                self.put('chandelier', x, 6.5*side, 0, 2.4, level=eaves-5.12)
                self.lit(x, 6.5*side, eaves-5.5, 485000, 24)
            for x in (-242, -168):
                for z in (13, 22):
                    self.put('pew', x, side*z, -90 if x == -168 else 90, 1.73, solid=True)
            for x in (-224, -186):
                self.put('curtain', x, side*28.7, 90+90*side, 2, sink=-3.45)
                self.put('standard', x-5, side*27.5, 90+90*side, 1.24, sink=-.1)
            self.put('runner', -205, side*24, 0, 1.23, level=floor+.015)
            self.put('runner', -205, side*9.5, 0, 1.59, level=floor+.016)
        for x in (-238, -216, -194, -172):
            self.put('runner', x, 0, 90, 2.2, level=floor+.034)
        # The middle carpet remains open. Four inward-facing map tables
        # share the floor with the offices used by the Human campaign.
        for x, z, yaw, image in [(-225, -20, 34, 'champion'), (-185, -20, -34, 'elder'),
                                  (-225, 20, 146, 'sentinel'), (-185, 20, -146, 'regent')]:
            self.put('council', x, z, yaw, 1.34, solid=True, level=floor)
            self.put('rosette', x, z, yaw, 1.25, sink=.265)
            self.statue(image, *shift(x, z, yaw, 0, -6), yaw, 1.17 if image == 'elder' else 1.74)
            for side in (-1, 1):
                self.put('seat', *shift(x, z, yaw, 3.48*side, 0), yaw-90*side, 1.45, level=floor)
        for x, z, yaw in ((-222, 9, 180), (-208, -12.4, 0), (-188, 9, 180)):
            self.office(x, z, yaw)
        for x in (-237, -173):
            self.statue('sentinel', x, -7, 0, 1.67)
            self.statue('sentinel', x, 7, 180, 1.67)
        self.mark('Hall of the Four Delegations', -205, 0,
                  'The four map tables share a single chamber. Corven receives the road reports opposite the public desks.')
        self.person('usher', 'Council Usher Tym', -234, 5, 'noble',
                    'Public copies on your right as you come from the west. The high desk opposite belongs to Corven.')
        self.person('scribe', 'Interpreter Nevi', -184, -15, 'scribe',
                    'A ship can have four names by the time it docks. We record the name her crew uses first.')
        self.walk('North to south gallery', (-205, -49), (-205, 0), (-205, 49))
        for name, (x, z) in CONTACTS.items():
            self.walk('Harbour contact ' + name, (x, 0), (x, z))
        # Two sheltered walks along the council wings and civic gardens.
        for sign in (-1, 1):
            for i, x in enumerate((-241, -229, -217, -193, -181, -169)):
                self.put('passage', x, sign*41, 90-90*sign, 2.39)
                for d in (-5.1, 5.1):
                    self.box('arcade', x+d, sign*41, 0, 1.68, 11.89, 1.94)
                self.box('arcade lintel', x, sign*41, 0, 11.92, 5, 1.94, DECK+6.9)
                self.put('merlon', x, sign*41, 0, 2.4, level=DECK+11.9)
                self.put('pew', x, sign*36, 90-90*sign, 1.46, solid=True)
                self.bed('lime', x, sign*62, 1.4)
                if i % 2 == 0:
                    self.put('jets', x+6, sign*62, 0, 1.61, solid=True)
            for x in (-154, -84):
                self.loft(x, sign*56, 2.84)
            self.houses([('archive', -126, 62*sign, 90+90*sign, 1.56),
                        ('manor', -103, 62*sign, 90+90*sign, 1.13)])
            self.put('cupola', -137, 60*sign, 0, 2.4, solid=True)
            self.put('jets', -114, 27*sign, 0, 2.95, solid=True)
            self.put('rosette', -114, 27*sign, 0, 2.25, sink=.62)
            for x in (-141, -87):
                self.statue('regent', x, 27*sign, 90 if x < -114 else -90, 2.55)
                for dx in (-6, 6):
                    self.bed('silver', x+dx, 34*sign, 1.07)
            for x in range(-138, -85, 10):
                self.put('trim', x, 16*sign, 0, 1.4)
                self.r.knot(*self.xy(x, 14*sign), 6, ('lily', 'aster', 'rose'), 1.96)
                self.put('pew', x, 40*sign, 90+90*sign, 1.21, solid=True)
        self.mark('Admiralty Gardens', -114, 15,
                  'The Admiralty looks across the fountains towards the harbour. Sea captains leave their requisitions in the north archive.')
        self.person('admiralty', 'Lieutenant Tenna', -119, -43, 'guard',
                    'Watch the signal lamps on the breakwaters. Both alight means the channel is clear.')


    def steps(self, x, z, yaw, width=5):
        # Treads descend into the shallow water. The first begins at the
        # edge of the deck and the last is a single step from the bed.
        for i in range(5):
            px, pz = shift(x, z, yaw, (i+.5)*.625, 0)
            y = DECK-.2*(i+1)
            self.box('sea stair', px, pz, yaw, .625, .21, width, y-.21)
            for d in (-.15625, .15625):
                self.put('bracket', *shift(px, pz, yaw, d, 0), yaw, 2, level=y-.24)

    def beacon(self, x, z, size):
        # Four masonry drums narrow towards an open lamp chamber. Even
        # the smaller pair at the elbow are visible above a ship's rigging.
        y = -.12
        for f in (1, .94, .88, .82):
            y = self.put('stonekeep', x, z, 0, size*f, level=y)-.055
        self.box('light tower', x, z, 0, size*2.41, y, size*2.41, -.12)
        y = self.put('ridge', x, z, 0, size*.56, level=y-.18)
        for side in (-1, 1):
            for direction in (-1, 1):
                self.put('column', x+side*size, z+direction*size, 0, size*.25, level=y-.04)
            self.put('lantern', x+side*size*.82, z, 0, size*.96, level=y+.18)
            self.lit(x+side*size*.82, z, y+size*.53, 397000, 26)
        self.put('coal', x, z, 0, size*1.51, level=y)
        self.put('finial', x, z, 0, size*.97, level=y+size*1.24)

    def breakwaters(self):
        # Follow one continuous, U-shaped circuit from either end of the
        # esplanade. The gap between the inner lights faces the grand pier.
        for sign in (-1, 1):
            for x in range(5, 221, 10):
                self.put('flagstone', x, 300*sign, 0, 2, level=DECK-.56)
                self.put('ashlar', x, 304.5*sign, 0, 2, level=DECK-9)
                self.put('merlon', x, 304.5*sign, 0, 2, level=DECK+.97)
                if x % 30 == 5 and x < 210:
                    self.lantern(x, 296*sign, 0, 1.38, light=True)
                elif x % 30 == 15:
                    self.put('cannon', x, 302.92*sign, 90-90*sign, 1.34, level=DECK, solid=True)
            self.box('breakwater', 110, 300*sign, 0, 220, 1.27, 10, -.07)
            self.box('breakwater parapet', 110, 304.5*sign, 0, 220, 2.6, 1.05, DECK-.12)
            for z in range(65, 295, 10):
                self.put('flagstone', 215, z*sign, 0, 2, level=DECK-.56)
                self.put('ashlar', 219.5, z*sign, 90, 2, level=DECK-9)
                self.put('merlon', 219.5, z*sign, 90, 2, level=DECK+.97)
                if z % 30 == 5:
                    self.lantern(211, z*sign, -90, 1.35, light=True)
                elif z % 30 == 15:
                    self.put('cannon', 217.92, z*sign, 90, 1.33, solid=True, level=DECK)
            self.box('breakwater', 215, 177.5*sign, 0, 10, 1.27, 235, -.07)
            self.box('breakwater parapet', 219.5, 177.5*sign, 0, 1.05, 2.6, 235, DECK-.12)
            for z in (88, 154, 236):
                self.steps(210, sign*z, 180)
            for x in (54, 132):
                self.steps(x, sign*295, sign*90)
            for x in (231, 239):
                for z in (56, 297):
                    self.put('shelf', x, sign*z, x+z, 1.33, level=-7.4)
            self.beacon(225, 300*sign, 3.68)
            self.beacon(215, 56*sign, 5.38)
            for i in range(24):
                self.put('boulder', 222+1.18*math.cos(i), sign*(72+i*9.35), 43*i, 1.97, level=-3.87)
            for i in range(22):
                self.put('boulder', 7+i*9.28, sign*(307+1.29*math.sin(i)), 32*i, 2.12, level=-4.3)
            self.walk('North breakwater' if sign < 0 else 'South breakwater',
                      (-14, sign*286), (-1, sign*286), (-1, sign*300), (215, sign*300), (215, sign*74))

    def quay_stock(self, x, z, yaw, kind):
        for i, key in enumerate(('cargo', 'cask', 'cask', 'grainbags', kind)):
            u, v = shift(x, z, yaw, (-1.5, 1, 1.69, 3.3, -4)[i], .21*(i % 2))
            self.put(key, u, v, yaw+3*i, 1.09, solid=i in (0, 3), level=DECK)

    def pier(self, z, length, width):
        # Each bay has a continuous walkable collider under its planks.
        # Pilings, rope rails and loading cranes sit outside the walking line.
        scale = width/2.5
        step = width/16
        self.box('pier deck', length*.5, z, 0, length, DECK+.02, width, -.02)
        for i in range(round(length/step)):
            self.put('bracket', (i+.5)*step, z, 180*(i % 2), scale, level=DECK-.12*scale)
        for side in (-1, 1):
            edge = z+side*(.5*width-.53)
            for x in range(4, length, 8):
                self.put('post', x, edge, 0, 1.45, level=-.14)
                if x % 32 == 4:
                    self.lantern(x, edge, 90-90*side, 1.26, light=x % 64 == 4)
                elif x % 32 == 12:
                    self.put('hawser', x, edge, 90, .91, level=-.27)
                if x % 32 == 20 and width >= 16:
                    self.quay_stock(x, edge-side*1.56, 0, 'bin')
            if width >= 16:
                x = length-11 if side < 0 else 35
                self.put('crane', x, edge, -90*side, 1.53, level=DECK)
                self.box('crane foot', x, edge-1.62*side, 0, 3.16, 6, 2.73, DECK)
                self.put('anchor', x-5, edge, 0, 1.48, level=DECK-.1)
        self.steps(length, z, 0)
        if width >= 16:
            self.steps(28, z+width*.5, -90)
        self.walk('Landing at ' + str(z), (-14, z), (0, z), (length-2, z))

    def vessel(self, name, x, z, yaw, scale):
        # x,z refer to the mast, not the centre of the asymmetric bowsprit.
        # Set the collision stem inside the gunwales, well below the canvas.
        draft, beam, length = {'flagship': (3.27, 8.9, 28.3), 'merchantman': (2.01, 6.68, 21.5),
                               'cutter': (1.22, 4.29, 12.36)}[name]
        self.put(name, x, z, yaw, scale, level=SEA-draft*scale, pivot=True)
        self.box('hull', x, z, yaw, beam*scale, 5.5*scale, length*scale, -.08)

    def harbour(self):
        self.breakwaters()
        for z, length, width in [(-245, 96, 16), (-170, 128, 16), (-76, 80, 8), (0, 152, 16),
                                 (76, 112, 16), (170, 88, 8), (245, 80, 8)]:
            self.pier(z, length, width)
        # Two squadrons, visiting traders and outbound vessels. Keep the
        # water between the beacon heads and the end of the pier open.
        for vessel in [
                ('flagship', 97, -20, 90, 1.88), ('flagship', 73, 21, 90, 1.61),
                ('flagship', 53, -263, 90, 1.52), ('flagship', 45, -227, -90, 1.46),
                ('flagship', 277, -105, 145, 1.73),
                ('merchantman', 43, -186, 90, 1.52), ('merchantman', 92, -155, -90, 1.31),
                ('merchantman', 69, 92, 90, 1.61), ('merchantman', 158, 143, 10, 1.06),
                ('merchantman', 275, 169, 138, 1.42),
                ('cutter', 42, -155, -90, 1.31), ('cutter', 44, -86, 90, 1.48),
                ('cutter', 58, -66, -90, 1.35), ('cutter', 111, -103, 39, 1.44),
                ('cutter', 40, 62, 90, 1.54), ('cutter', 76, 62, 90, 1.44),
                ('cutter', 147, 246, 132, 1.37), ('cutter', 278, 75, 21, 1.56)]:
            self.vessel(*vessel)
        for i, z in enumerate((170, 245)):
            for side in (-1, 1):
                for j, x in enumerate((18, 36, 54, 73)):
                    boat = 'skiff' if (i+j+(side > 0)) % 3 == 0 else 'trawler'
                    height = SEA-(.20 if boat == 'skiff' else .56)
                    self.put(boat, x, z+side*6.48, 90*side+j*3, 1.33, level=height, solid=True)
                    if boat == 'skiff':
                        self.put('oar', x, z+side*6.48, -15*side, 1.12, level=height+1.07)
                    self.put('net', x, z+side*3.8, 90, 1.19, level=.81)
                    self.put('catch', x+1.5, z+side*3, 15*side, 1.17, level=DECK)
            for j in range(4):
                self.put('trawler', 113+j*19, z+19*math.cos(i+j), 109*j+i*67, 1.41,
                         level=SEA-.59, solid=True)
        for z in (-204, -116, 124, 205, 268):
            self.put('jetty', 6, z, 90, 1.33, level=DECK-.56)
            self.box('skiff deck', 5.95, z, 0, 12, 1.18, 5.6, .02)
            self.put('skiff', 9, z+5.3, 76, 1.11, level=.58, solid=True)
            self.put('skiff', 5, z-5.3, -83, 1.14, level=.58, solid=True)
            self.steps(12, z, 0)
        for side in (-1, 1):
            self.put('standard', 148, 6*side, 90, 1.6, level=DECK)
            self.put('wheel', 147.83, 6*side, 90, 1.66, level=DECK+.64)
        self.mark('The Fleet Steps', -5, 0,
                  'The eastern pier runs between the two flagships. The twin lights beyond the pier mark the deep channel.')
        self.mark('Naval Arsenal', -7, -245,
                  'The northern berths serve the guard squadron. The guns on the breakwater cover the mouth of the harbour.')
        self.mark('The Herring Stairs', -9, 170,
                  'Fishing crews divide the morning catch here. Oars, salt barrels and spare nets occupy the short landings.')
        self.person('harbour', 'Nolan Wharf', -5, -11, 'sailor',
                    'Keep the loading lanes clear, please. The sea does not negotiate with a timetable.')
        self.person('clerk', 'Petra Salt', -5, 8, 'scribe',
                    'Which vessel are you looking for? I keep passenger names here and freight at the warehouse.')
        self.person('coxswain', 'Coxswain Venn', -9, -240, 'soldier',
                    'See the lamps at the elbow of the wall? We take the watch from there at dusk.')
        self.person('netter', 'Hessa Twine', -10, 175, 'sailor',
                    'A wet net is a poor bed for a fish. Mind the crates on your way down.')


    def esplanade(self):
        """Connect the seven landings with one continuous stone waterfront."""
        # The main processional road already supplies the two middle bays.
        # Keep the walking surface within 3 cm of the supporting terrain.
        for i in range(-30, 31):
            z = 10*i
            if i:
                for column, x in enumerate((-15, -5)):
                    self.put('flagstone', x, z, 90*((i+column) % 4), 2, sink=.542)
            self.r.paint(*self.xy(-10, z), 18, 'rock', 1)
            if abs(z) > 290 or any(abs(z-p) <= 10 for p in (-245,-170,-76,0,76,170,245)):
                continue
            # Quay facing just above the water, with paired timber fenders.
            self.put('ashlar', -.44, z, 90, 2, sink=9.84)
            for end in (-3.9, 3.9):
                self.put('post', .21, z+end, 0, 1.18, level=-.25)
        for i,z in enumerate((-288,-269,-220,-199,-144,-122,-92,-56,-26,
                              28,55,98,126,150,194,214,266,286)):
            self.lantern(-9.1, z, -90, 1.63, light=True)
            if i % 3 == 0:
                self.put('anchor', -9.6, z+1.8, 90, 1.46)

    def waterfront(self):
        # The broad avenue terminates at the customs house. Seven separate
        # loading lanes let a visitor reach each working pier from dry land.
        for z, lane in ((-245, 'Powder Lane'), (245, 'The Lobster Run')):
            self.road(lane, 5, [(-70, z), (-14, z)])
        self.houses([
            ('hall', -51, -262, 0, 1.44), ('turret', -30, -261, -5, 1.64),
            ('barn', -51, -226, 180, 1.25), ('tower', -30, -224, 92, 1.45),
            ('smith', -54, -202, 86, 1.32), ('hall', -30, -196, 88, 1.15),
            ('hoist', -48, -149, 174, 1.39), ('store', -27, -145, 85, 1.41),
            ('barn', -51, -119, 0, 1.48), ('bluehall', -29, -115, 92, 1.47),
            ('boathouse', -53, -94, 90, 1.48), ('shelter', -28, -92, 91, 1.35),
            ('archive', -52, -53, 91, 1.69), ('tower', -28, -55, 88, 1.74),
            ('greenhall', -49, -27, -1, 1.71), ('turret', -27, -24, 1, 1.71),
            ('tallhouse', -52, 25, 174, 1.56), ('tower', -29, 24, 91, 1.54),
            ('inn', -48, 53, -4, 1.26), ('steward', -28, 52, 7, 1.33),
            ('marquee', -51, 94, 180, 1.18), ('store', -29, 96, 88, 1.45),
            ('barn', -53, 120, 88, 1.31), ('boathouse', -29, 126, 95, 1.31),
            ('weaver', -52, 149, 0, 1.32), ('cottage', -27, 151, 90, 1.58),
            ('boathouse', -53, 188, 2, 1.54), ('boathouse', -33, 187, -7, 1.22),
            ('lean', -55, 210, 86, 1.22), ('lodge', -31, 208, 88, 1.88),
            ('shelter', -46, 228, -1, 1.68), ('loft', -26, 232, 93, 1.23),
            ('smith', -50, 259, 180, 1.19), ('store', -29, 261, 176, 1.34),
        ])
        for z in (-287, -182, -134, -42, 38, 109, 136, 222, 287):
            self.supplies(-44, z, 90, 'timber' if z % 2 else 'cargo')
            self.put('cart', -54, z, 84+z % 15, 1.18, solid=True)
        for z in (-266, -236, -206, -193, -147, -132, -114, -88, -57, -32,
                  31, 48, 101, 117, 150, 199, 226, 257, 265):
            self.quay_stock(-4, z, 90, 'catch' if z > 100 else 'sack')
        for z in (-253, -181, -162, -105, 86, 140, 182, 230):
            self.put('crane', -.8, z, 180, 1.27, level=DECK)
            self.box('crane base', -2.1, z, 0, 2.63, 6.72, 2.24)
        for z in (-245, -170, -76, 76, 170, 245):
            self.r.bunting(*self.xy(-27, z), 90, 1.48)
            self.put('sign', -8, z+5, -90, 1.16, sink=.28)
        for z in (157, 181, 201, 224, 257, 281):
            self.put('rack', -22, z, 92, 1.22, solid=True)
            self.put('net', -22, z+2.2, 10, 1.07, sink=.23)
            for i in range(4):
                self.put('catch', -20.4, z-1.51+i*.95, 90+i, 1.04)
        for z in (-250, -178, -88, -10, 13, 63, 99, 164, 236):
            self.put('board', -19, z, 90, 1.15, solid=True)
        self.put('cupola', -42, -42, 0, 2.1, solid=True)
        self.put('cupola', -42, 37, 0, 1.8, solid=True)
        self.put('sign', -32, 42, 90, 1.36)
        for i, z in enumerate((-236, -82, 91, 254)):
            for x in (-48, -39):
                self.r.meal(*self.xy(x, z), 0)
            self.lantern(-43, z+2, 180, 1.23, True)
        self.mark('Customs House', -31, -14,
                  'The clerk checks sealed dispatches at the high desk. The scale sheds stand along the next lane north.')
        self.mark('The Dry Boot', -32, 42,
                  'Maribel Quay keeps a dry room and a hot meal for the crews coming off the late tide.')
        self.person('maribel', 'Maribel Quay', -34, 42, 'merchant',
                    'Off the water at last, are you? Leave your worries with your wet boots.')
        self.person('watch', 'Watch Officer Corra', -22, -14, 'guard',
                    'Have your papers to hand. A wet seal will cost you a walk back to the council.')
        self.person('rope', 'Dockwright Iver', -9, -162, 'sailor',
                    'The northern crane unloads iron. Canvas and cloth come down on the south side.')
        self.person('supplies', 'Storekeeper Marda', -42, 83, 'worker',
                    'Camp stores go on the early boat. They have to reach the quartermaster before dark.')

    def markets(self):
        # Covered offices on Letter Row, open-air produce and cloth in the
        # south arcade. Both converge on the long west processional street.
        self.houses([
            ('chapel', -425, -56, 90, 1.47), ('hall', -398, -58, 0, 1.46),
            ('archive', -370, -59, 3, 1.79), ('greenhall', -345, -57, 0, 1.54),
            ('tallhouse', -321, -59, -3, 1.56), ('manor', -291, -58, 2, 1.39),
            ('inn', -423, -25, 6, 1.42), ('turret', -399, -26, 2, 1.91),
            ('archive', -288, -23, 0, 1.67), ('tower', -311, -25, 0, 1.38),
            ('shelter', -422, 25, 183, 1.63), ('marquee', -394, 26, 183, 1.1),
            ('marquee', -361, 27, 180, 1.2), ('marquee', -326, 27, 179, 1.13),
            ('inn', -288, 27, 182, 1.42), ('cottage', -430, 59, 171, 1.54),
            ('loft', -418, 58, 182, 1.39), ('store', -405, 57, 174, 1.46),
            ('weaver', -387, 57, 186, 1.37), ('hall', -358, 58, 181, 1.47),
            ('smith', -328, 57, 180, 1.34), ('bluehall', -303, 60, 188, 1.56),
            ('shelter', -282, 57, 178, 1.36),
        ])
        for x in (-389, -322):
            spire(self, x, -25, 2.42, 2, True)
        for i, x in enumerate((-377, -361, -345, -331)):
            self.put('counter', x, -26, 0, 1.28, solid=True)
            self.office(x, -21, 0)
            self.put('standard', x+5, -26, 0, 1.08)
            self.r.planter(*self.xy(x-3.12, -21))
            self.lantern(x+3, -21, 0, 1.2, True)
            self.r.meal(*self.xy(x, -35), 0)
        self.put('board', -343, -15, 0, 1.32, solid=True)
        for n, x in enumerate((-426, -407, -391, -378, -361, -345, -327, -313, -289)):
            self.r.market(*self.xy(x, 14.4), 180, 'stall' if n % 2 else 'greengrocer',
                          ('wine', 'grain', 'produce', 'cargo')[n % 4])
            self.supplies(x, 36, 0, 'produce' if n % 2 else 'wine')
            for dx in (-3, 3):
                self.r.planter(*self.xy(x+dx, 35))
            if n % 2:
                self.put('outfits', x+1, 20, 180, 1.19, solid=True)
        for x in range(-432, -275, 24):
            self.r.bunting(*self.xy(x, 43), 90)
            self.r.bunting(*self.xy(x, -43), 90)
            for z in (-36, 36):
                self.bed('lime', x-1, z, 1.15)
        self.mark('Letter Row', -359, -16,
                  'The dispatch office, bank and trade board share a covered court. Couriers come through the west gate.')
        self.person('bank', 'Edwin Lockmere', -377, -17, 'merchant',
                    'Take your time checking the entry. The small print matters as much as the seal.')
        self.person('post', 'Kellan Post', -361, -17, 'scribe',
                    'Something to send home? I will check the address before it leaves.')
        self.person('trade', 'Ressa Fairwind', -339, -16, 'merchant',
                    'Buying, selling, or just comparing? Make your offer clear enough for a stranger to understand.')
        self.person('goods', 'Berron Tidewick', -391, 10, 'merchant',
                    'Something for the voyage or the road? There is no point paying for more than you need.')
        self.person('tailor', 'Elaith Sailsong', -345, 10, 'aelari',
                    'A good cloak should suit the journey. Try moving in it before you decide.')
        self.walk('Trade board', (-340, 0), (-339, -16))


    def range_houses(self, names, x, z, yaw, step, size, dress='homes'):
        """A row facing the lane, with an irregular frontage and a clear footway."""
        for i, name in enumerate(names.split()):
            u, v = shift(x, z, yaw, step*i, math.sin(i*1.93)*1.21)
            angle = yaw+3.5*math.sin(i*1.71)
            scale = size*(1+.08*math.sin(i*2.54))
            self.houses([(name, u, v, angle, scale)])
            px, pz = shift(u, v, angle, -step*.21, min(step*.52, 8.6))
            if dress == 'homes':
                self.r.planter(*self.xy(px, pz))
                self.r.knot(*self.xy(px, pz), 3, ('aster', 'lily', 'rose'), .81)
                self.put('laundry' if i % 2 else 'seat',
                         *shift(px, pz, yaw, 4.4, 0), yaw, 1.15)
            else:
                self.supplies(px, pz, yaw, dress)
            if i % 2 == 1:
                self.lantern(*shift(u, v, yaw, step*.38, 6), yaw)
            else:
                self.put('sign', *shift(u, v, yaw, step*.26, 7), yaw, 1.12, sink=.34)

    def highlands(self):
        # Korrath public debate and memorial tending. The open side of the
        # stone circle looks down the visiting scholars' lane to the east.
        self.road('Stone Witness Lane', 5, [(-399, -222), (-354, -222), (-264, -222)])
        self.mark('Korrath Witness Court', -399, -222,
                  'Speakers face the public stones. The Drom Kar copyists keep teaching texts in the long houses across the lane.')
        self.r.paint(*self.xy(-399, -222), 31, 'rock', .85)
        for i in range(1, 16):
            turn = 90+i*22.5
            x, z = shift(-399, -222, turn, 0, 24)
            self.put('rune', x, z, turn+180, 2.34 if i % 2 else 3.79, solid=True, sink=.44)
            self.put('scree', x, z, turn, 1.18, sink=.34)
            if i % 2 == 1:
                self.put('pew', *shift(-399, -222, turn, 0, 17), turn+180, 1.71, solid=True)
                self.put('pew', *shift(-399, -222, turn, 0, 11), turn+180, 1.23, solid=True)
            else:
                self.r.knot(*self.xy(x, z), 6, ('grasses', 'aster', 'violet'), 2.71)
        self.put('rosette', -399, -222, 0, 1.92, sink=.55)
        self.statue('elder', -430, -222, 90, 1.91)
        for x in (-427, -400, -373):
            self.bed('pine', x, -256, 2.05)
            self.bed('pine', x-6, -251, 1.48)
            self.bed('pine', x+4, -264, 1.98)
            self.put('boulder', x, -253, 36, 2, sink=2.41, solid='rock')
        for x in (-430, -408, -386):
            self.put('lodge', x, -186, 90, 2.18, solid=True)
            self.put('gable', x, -186, 90, 2.18, pivot=True)
            self.put('totem', x+3, -178, 0, 1.31, solid=True)
        self.range_houses('hall archive lodge', -333, -254, 0, 23, 1.31, 'timber')
        self.range_houses('lodge lodge lodge lodge', -284, -188, 180, 18, 2.07, 'grain')
        for x in (-340, -278):
            gate(self, x, -222, 90, 'dragons', 2.42, 3.91, 1.23)
            self.put('coal', x, -210, 0, 1.46)
            self.put('coal', x, -234, 0, 1.46)
        for x in (-326, -308, -290):
            for side in (-1, 1):
                self.office(x, -222+side*11, 90+90*side)
                self.put('totem', x-5, -222+side*12, 47, 1.21, solid=True)
        self.statue('elder', -365, -180, 135, 1.48)
        self.range_houses('lodge archive lodge', -427, -150, 0, 23, 1.49, 'wine')
        self.range_houses('smith lodge hall', -379, -94, 180, 23, 1.21, 'timber')
        self.range_houses('lodge lodge lodge lodge', -337, -152, 0, 17, 1.96, 'grain')
        self.range_houses('lodge archive lodge', -282, -94, 180, 23, 1.4, 'wine')
        for z in (-127, -117):
            for x in (-429, -418, -407, -396, -385, -374):
                self.r.meal(*self.xy(x, z), 90)
                self.put('awning', x, z, 0, 1.94)
            for x in (-335, -284):
                self.bed('pine', x, z, 1.74)
        self.put('firepit', -309, -123, 0, 2.16, solid=True)
        for i in range(6):
            yaw = i*60
            x, z = shift(-309, -123, yaw, 0, 10)
            self.put('seat', x, z, yaw, 1.71)
            self.put('totem', *shift(x, z, yaw, 0, 2.5), yaw+180, 1.24, solid=True)
        for x in (-432, -390, -342, -301, -276):
            self.bed('pine', x, -284, 1.65)
            self.put('boulder', x+6, -287, x, 1.94, sink=2.45, solid='rock')
            self.bed('pine', x-6, -288, 2.12)
        for z in (-268, -234, -208, -138, -86):
            self.put('crag', -459, z, z, 1.22, sink=3.8, solid='rock')
            self.bed('pine', -458, z+8, 2.1)
        self.mark('The Open Tables', -397, -122,
                  'Highland householders share supper under canvas. A place is kept for travellers and their interpreters.')
        self.person('tutor', 'Saerith', -308, -217, 'noble',
                    'How would you explain that to someone from another homeland? Start with what you both know.')
        self.person('keeper', 'Speaker Igra', -406, -220, 'korrath',
                    'In this court we stand to make our case. Those on the benches must listen first.')
        self.person('cook', 'Tavrin Reed', -408, -122, 'cook',
                    'A bowl of barley and hot broth. Trade me a story from the road when you have finished it.')
        self.person('mason', 'Brel the Cutter', -298, -111, 'korrath',
                    'The tide eats a shallow letter. I cut the public stones twice as deep as we do at home.')
        self.walk('Debating circle', (-264, -222), (-354, -222), (-399, -222))

    def forge(self):
        # Dwarven chain makers build the boom fittings beside the dock.
        # The three roofed forge courts face across a shared rail crossing.
        self.road('Anchor Works', 5, [(-264, -220), (-166, -220), (-70, -220)])
        for i, x in enumerate((-215, -117)):
            self.houses([('hoist', x-13, -253, 0, 1.56), ('smith', x+13, -252, 0, 1.46)])
            for dx in (-29, 29):
                spire(self, x+dx, -245, 2.42, 3+i)
                self.put('anchor', x+dx, -241.55, 0, 4.36, sink=-5)
            gate(self, x, -234, 0, 'dragons', 2.75, 3.91, 1.23)
            for dx in (-17, 17):
                self.put('orecart', x+dx, -231, 90, 1.54, solid=True)
                self.put('ore', x+dx, -231, 22, 1.81, sink=-.66)
                self.supplies(x+dx+5, -231, 0, 'timber')
            for n in range(25):
                self.put('track', x, -254+3*n, 0, 1, sink=.11)
            for dx in (-17, 17):
                self.put('forgepit', x+dx, -202, 0, 1.95, solid=True)
                self.put('bellows', x+dx+4, -202, 0, 1.14, solid=True)
                self.put('coal', x+dx, -202, 0, 1.66, sink=-1.58)
                self.put('anvil', x+dx-2, -208, 0, 1.33, solid=True)
                self.put('workbench', x+dx+2, -208, 30, 1.15, solid=True)
                self.put('derrick', x+dx, -186, 0, 1.39, solid=True)
                self.put('arms', x+dx+4.5, -186, 0, 1.16, solid=True)
                self.put('grindstone', x+dx-5, -186, 0, 1.32, solid=True)
                self.r.paint(*self.xy(x+dx, -202), 14, 'rock', .91)
            self.put('orecart', x, -193, 0, 1.83, solid=True)
        self.range_houses('hall smith shelter', -241, -151, 0, 24, 1.48, 'cargo')
        self.range_houses('greenhall smith tower', -191, -94, 180, 24, 1.44, 'timber')
        self.range_houses('bluehall hoist barn', -145, -150, 0, 24, 1.46, 'wine')
        self.range_houses('store archive hall', -93, -96, 180, 24, 1.4, 'cargo')
        for i, x in enumerate((-241, -220, -199, -143, -119, -95)):
            self.put('crane', x, -125, 180*i, 1.68)
            self.box('cargo crane', x+(-1)**i*1.78, -125, 0, 3.37, 5, 3.74)
            self.put('anchor', x-4, -125, 0, 3.07, solid=True)
            self.supplies(x-5, -117, 0, 'cargo')
            self.supplies(x+6, -132, 0, 'timber')
            self.put('cart', x+6, -116, 90, 1.21, solid=True)
        for x in range(-246, -79, 23):
            self.put('derrick', x, -286, 0, 1.46, solid=True)
            self.r.stock(*self.xy(x+5, -286), 0, 'timber')
            self.put('orecart', x-6, -286, 90, 1.23, solid=True)
        self.mark('Kar Durn Anchor Works', -167, -220,
                  'Dwarven smiths proof the harbour chain one link at a time. The twin ore rails run through their yards.')
        self.mark('The Weighing Yard', -164, -124,
                  'The cranes weigh repaired anchors before their return to the fleet. Look for the iron stamps on the workbenches.')
        self.person('repair', 'Dorrik Rivetforge', -201, -211, 'dwarf',
                    'Salt gets into places you would never expect. Let us check the edge and the fastenings.')
        self.person('forge', 'Chain Tester Brina', -127, -205, 'dwarf',
                    'You can hear a weak link. The ring dies before the hammer comes up.')
        self.person('balance', 'Weigher Tolm', -104, -122, 'dwarf',
                    'An empty hook should balance the beam. It takes two of us to check a great anchor.')
        self.person('porter', 'Freight Porter Lysa', -171, -181, 'worker',
                    'Iron comes off the north road. We leave the harbour lane clear for the finished fittings.')
        self.walk('Forge crossing', (-264, -220), (-166, -220), (-70, -220))


    def heartlands(self):
        # The Human quarter has a double row of gabled terraces. Its
        # garrison and chapel share a carriage court with the public clinic.
        self.road('The Drapers Lane', 5, [(-444, 220), (-354, 220), (-264, 220)])
        self.road('The Watch Parade', 5, [(-444, 124), (-354, 124), (-264, 124)])
        self.range_houses('hall archive hall', -427, 94, 0, 26, 1.34)
        self.range_houses('bluehall almonry tallhouse weaver', -338, 96, 0, 18, 1.4)
        self.range_houses('turret hall tower', -377, 151, 180, 25, 1.43, 'grain')
        self.range_houses('greenhall archive chapel', -286, 151, 180, 24, 1.43)
        for x in (-430, -419, -408, -397, -386, -375):
            self.put('butt', x, 106, 0, 1.37, solid=True, sink=.26)
            self.put('arms', x+3.6, 113, 90, 1.09, solid=True)
            self.put('quintain', x, 138, 180, 1.18, solid=True)
            self.r.knot(*self.xy(x, 103), 5, ('grasses', 'posy'), 2)
        for x in (-333, -289):
            self.put('physic', x, 113, 0, 1.12, solid=True)
            self.put('cart', x+7, 109, 94, 1.19, solid=True)
            self.put('trim', x, 132, 0, 2.15)
            for j in range(-4, 5):
                self.r.knot(*self.xy(x+j, 134), 4, ('sunflower', 'lily', 'aster', 'violet'), 1.24)
            self.bed('chestnut', x+10, 134, 1.06)
        self.put('fountain', -308, 112, 0, 1.96, solid=True, sink=.2)
        self.statue('angel', -308, 135, 180, 2.08)
        self.mark('Heartlands Parade', -391, 124,
                  'The Human watch trains at the west end of this street. The chapel garden supplies the clinic at the other end.')
        # Narrow houses clustered around a pair of courtyards. Visitors
        # enter along the main streets and can cut through on foot.
        self.range_houses('lean cottage weaver store loft', -431, 188, 0, 15, 1.26)
        self.range_houses('inn greenhall steward cottage', -338, 188, 0, 19, 1.25)
        self.range_houses('turret tallhouse dormer store', -370, 236, 180, 20, 1.36)
        self.range_houses('smith tallhouse chapel lean', -285, 236, 180, 18, 1.36)
        self.range_houses('loft tallhouse cottage lean weaver', -434, 260, 0, 15, 1.26)
        self.range_houses('greenhall hall cottage bluehall', -341, 260, 0, 19, 1.11)
        for x in (-425, -379, -330, -288):
            self.r.market(*self.xy(x, 211), 0, 'stall', 'produce')
            self.r.meal(*self.xy(x+5, 205), 0)
            self.put('outfits', x-4, 205, 0, 1.14, solid=True)
            self.bed('chestnut', x-11, 211, 1.06)
            self.r.bunting(*self.xy(x, 220), 90, 1.24)
        for x in (-403, -308):
            self.put('stonewell', x, 210, 0, 1.23, solid=True)
            self.bed('lime', x+6, 207, 1.38)
            self.put('seat', x-4, 212, 90)
            self.put('bucket', x+2, 210, 0)
        self.range_houses('loft store weaver cottage lean dormer loft hall store cottage', -457, 278, 90, 18, 1.34)
        self.range_houses('store cottage loft lean weaver dormer tallhouse cottage', -294, 287, 180, 19, 1.31)
        self.mark('Drapers Court', -402, 220,
                  'Canvas dries over the wells. The upper floors house families who came east from the Heartlands.')
        self.person('clinic', 'Tess Arden', -333, 117, 'worker',
                    'Tell me what you need in your own words. We will find a way to make you comfortable.')
        self.person('training', 'Arven Lark', -413, 118, 'guard',
                    'Show me your stance before your strength. Try it once without rushing.')
        self.person('drill', 'Sergeant Pen', -377, 133, 'soldier',
                    'If you are looking for the ship company, they practise with the watch until the midday bell.')
        self.person('linen', 'Linen Dyer Vess', -380, 216, 'merchant',
                    'Stay clear of the wet blue. It settles beautifully on wool and just as well on boots.')
        self.person('porter-s', 'South Warden Barl', -268, 293, 'guard',
                    'The high street takes you straight to the north gate. Take the great avenue east for the fleet.')
        self.walk('Parade ground', (-444, 124), (-354, 124), (-264, 124))

    def arbours(self):
        # The Aelari walk below the trees. Four sheltered sectors alternate
        # between tree halls, a nursery, open markets and a ward garden.
        self.road('Canopy Walk', 5, [(-264, 222), (-166, 222), (-70, 222)])
        self.road('Lantern Walk', 5, [(-264, 124), (-166, 124), (-70, 124)])
        greens = ('fern', 'violet', 'orchid', 'grasses', 'lily')
        for i, (x, z) in enumerate(((-216, 124), (-117, 124), (-216, 222), (-117, 222))):
            for side in (-1, 1):
                for turn in (-1, 1):
                    self.bed('gold' if (i+side) % 2 else 'silver',
                             x+turn*32, z+side*31, 1.63, greens)
                    self.bed('glow', x+turn*26, z+side*24, 1.19, greens)
                    self.bed('silver', x+turn*34, z+side*12, 1.27, greens)
                    self.lantern(x+turn*28, z+side*6, 90-90*side, 1.38)
                    self.r.knot(*self.xy(x+turn*28, z+side*6), 12, greens, 2.24)
                for offset in (-20, 20):
                    self.put('shrub', x+offset, z+side*19, 0, 1.43, solid='trunk')
                    self.r.knot(*self.xy(x+offset, z+side*19), 10, greens, 3.41)
                self.put('rosette', x, z+side*14, 0, 1.94, sink=.58)
            self.r.paint(*self.xy(x, z), 24, 'dirt', .51)
            for dx in (-27, 27):
                self.put('vinearch', x+dx, z, 90, 1.89)
                for dz in (-4.63, 4.63):
                    self.box('vine arch pillar', x+dx, z+dz, 90, 2.46, 8.72, 2.14)
            self.put('rosette', x, z, 0, 1.38, sink=.39)
        # The sanctuary rises in the tree line. The four-way lantern
        # crossroads remains open to carts carrying young trees to the quays.
        self.put('shrine', -216, 95, 0, 2.22, solid=True)
        self.put('treehall', -216, 151, 180, 1.51, sink=1.31, solid=True)
        self.put('treehall', -117, 94, 0, 1.5, sink=1.34, solid=True)
        self.put('treehall', -216, 252, 180, 1.58, sink=1.31, solid=True)
        self.put('treehall', -117, 252, 180, 1.39, sink=1.25, solid=True)
        for x, z in ((-216, 124), (-117, 124), (-216, 222), (-117, 222)):
            for dx in (-16, 16):
                for sign in (-1, 1):
                    self.put('spire', x+dx, z+sign*29, 0, 1.66+(.35 if sign == 1 else 0), solid=True)
                    self.put('pew', x+dx, z+sign*12, 90+90*sign, 1.37, solid=True)
                    self.r.knot(*self.xy(x+dx, z+sign*14), 6, greens, 1.86)
            gate(self, x, z, 90, 'sunarch', 2.01, 3.14, .96, 1.49)
        for x, z in ((-216, 111), (-117, 137), (-216, 209), (-117, 209)):
            self.put('jets', x, z, 0, 1.61, solid=True)
            for dx in (-7, 7):
                self.put('trim', x+dx, z, 90, 1.33)
                self.r.knot(*self.xy(x+dx, z), 13, ('rose', 'aster', 'lily'), 2.13)
        for x, z in ((-117, 153), (-216, 192), (-117, 192)):
            self.put('gazebo', x, z, 0, 1.64)
            self.office(x, z, 0)
            self.r.knot(*self.xy(x+4, z), 13, greens, 2.64)
            self.r.knot(*self.xy(x-4, z), 13, greens, 2.64)
        for x in (-247, -188, -141, -88):
            self.put('silk', x, 287, 0, 1.51, solid=True)
            self.supplies(x-4, 283, 0, 'produce')
            self.bed('silver', x+6, 289, 1.51, greens)
        for x in range(-240, -80, 12):
            if abs(x+166) < 8:
                continue
            self.bed('pine' if x % 24 else 'gold', x, 288, 1.42, greens)
            for dz in (-3, 3):
                self.r.knot(*self.xy(x, 289+dz), 9, greens, 3.3)
        for x in (-228, -209, -127, -109):
            for z in (108, 203, 236):
                self.bed('apricot' if z < 222 else 'plum', x, z, 1.06, greens)
        self.mark('The Aelari Lantern Court', -216, 124,
                  'The Aelari delegation receives visitors under the canopy. An aisle of flowering trees leads to their hall.')
        self.mark('Green Quay Nursery', -117, 222,
                  'Growers shelter young saplings in woven screens before the sea crossing. The gardeners keep the lanterns lit together.')
        self.person('warden', 'Lantern Warden Sael', -221, 120, 'aelari',
                    'Walk with me as far as the arch. At sunset we light both sides of the avenue at once.')
        self.person('herbs', 'Herbalist Tera', -117, 146, 'aelari',
                    'Ships carry dried leaves. Here on the quay we can still brew them fresh.')
        self.person('trees', 'Nursery Keeper Aris', -113, 199, 'aelari',
                    'A windbreak is worth a week of watering on the east coast. Look how the leaves turn inland.')
        self.person('host', 'Envoy Syl', -218, 197, 'aelari',
                    'The chamber is open to all four delegations. Visitors to our household are welcome here under the trees.')
        self.walk('Canopy crossing', (-264, 222), (-166, 222), (-70, 222))



def build(r, center):
    """Append Tidehold to a prepared realm. All exported route positions are global."""
    port = Port(r, center)
    seed, r.seed = r.seed, Random(353601)
    try:
        port.district_roads()
        port.defences()
        port.council()
        port.harbour()
        port.waterfront()
        port.esplanade()
        port.markets()
        port.highlands()
        port.forge()
        port.heartlands()
        port.arbours()
    finally:
        r.seed = seed
    return port.data


if __name__ == '__main__':
    import sys
    if sys.argv[1:] == ['--prepare-fleet']:
        _prepare()
