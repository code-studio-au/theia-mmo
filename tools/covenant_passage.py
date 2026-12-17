"""Q030 Hidden Passage. A shared, open-roofed guard court off the Archive Steps."""
import json
from pathlib import Path

from covenant_capital import KINGDOM
from covenant_encounters import _group
from covenant_models import KEYS
from covenant_seats import gate, spire
from covenant_streets import Streets


GROUP = 93030
ENTRY = (5890, 4745)
SORN = (5890, 4730)
ARCHIVE = (5890, 4722)


def _court(scene):
    """Keep the Royal Circuit, the central fighting lane and the arrest clear."""
    x, z = SORN
    put = scene.put

    def wall(a, b, yaw, scale, sink):
        top = put('ashlar', a, b, yaw, scale, sink=sink)
        put('merlon', a, b, yaw, scale, level=top-.045)
        scene.box('curtain', a, b, yaw, 5*scale, 5*scale, .5*scale, top-5*scale)

    # The ground falls over two metres from the public road to the archive.
    # Step the side walls downhill and bury each foot below its lowest corner.
    for side in (-1, 1):
        for offset in (-8, -2, 4, 10):
            wall(x+8*side, z+offset, 90*side, 1.2, .48)
        spire(scene, x+8*side, z+13, 1.12)
        wall(x+5.73*side, z+13, 0, 1., .16)
        put('lamp', x+4.35*side, z+13.8, -90*side, sink=.04)
        put(KINGDOM['standard'], x+5.7*side, z+13.29, 0, .48, sink=-.47)
        put(KINGDOM['standard'], x+2.7*side, z-10.69, 0, .51, sink=-.53)
        base = put('plinth', x+6.85*side, z+1, 0, .97, solid=True, sink=.18)
        put('sentinel', x+6.85*side, z+1, -90*side, .97, level=base-.04)
    for offset in (-5.4, 0, 5.4):
        wall(x+offset, z-11, 180, 1.08, .19)

    # The mesh narrows above the jambs. Close the underside of the arch
    # beneath the standard gate header, leaving a 2.7 m wide walking line.
    gate(scene, x, z+13, 0, s=1.25, pillar=1.62, depth=2.24)
    scene.box('soffit', x, z+13, 0, 2.7, 1., 2.3, scene.ground(x, z+13)+2.75)
    # Overlap the worn ends of the stones along the grade.
    for i in range(18):
        put('setts', x+(.08 if i % 2 else -.08), z+18-1.55*i,
            180*(i % 2)+(i % 3-1)*4, sink=.29)

    # A requisition desk at the protected end of the passage. Stack the copy,
    # ledger and lamp on the actual tabletop, leaving space east for the marshal.
    a, b = ARCHIVE
    top = put('table', a, b-1.45, 0, 1.16, solid=True, sink=.075)
    put(KINGDOM['map'], a-.39, b-1.41, -7, level=top-.004)
    put(KINGDOM['books'], a+.84, b-1.43, 90, level=top-.008)
    put('lantern', a+.38, b-1.69, 12, level=top-.008)
    put('seat', a-4.8, b-1.7, 3, 1.04, solid=True, sink=.06)
    put('lamp', a-2.1, b-1.9, 90, sink=.05)
    for side, offset in ((-1, -4), (1, 9)):
        u, v = x+side*6.8, z+offset
        lid = put('bin', u, v, 5, sink=.085)
        top = put('bin', u, v, -9, .83, level=lid)
        scene.box('crates', u, v, 5, .94, top-scene.ground(u, v)+.16, .79)
        put('cask', u-.34*side, v+1.1, 24, solid=True, sink=.065)


def install(zone, surface, realm):
    """Append ordinary editor rows for the exporter's regional layer spill."""
    if any(g['id'] == GROUP for g in zone['spawn_groups']) or any(
        GROUP < row['id'] < 93200 for key in ('objects', 'scenery') for row in zone[key]
    ):
        raise ValueError('Hidden Passage authoring IDs already in use')

    assets = json.loads((Path(realm)/'scenery/catalog.json').read_bytes())['assets']
    prefabs = {Path(a['source']['prefab']).stem: a for a in assets}
    models = {key: prefabs[stem] for key in (KEYS | KINGDOM).values()
              if (stem := key.split('/')[-1]) in prefabs}
    scene = Streets(zone, surface, models)
    _court(scene)
    rows = []
    for key, (_, px, py, pz, yaw, scale), _, _ in scene.entries:
        model = models[key]
        rows.append(dict(id=GROUP+1+len(rows), name=model['name'], asset=model['id'],
                         position=[round(px+scene.x0, 3), py, round(pz+scene.z0, 3)],
                         yaw_degrees=yaw, scale=scale))
    boxes = []
    for name, x, z, yaw, w, d, bottom, top in scene.solids:
        pose = dict(position=[x, (bottom+top)/2, z], yaw_degrees=yaw, size=[2*w, top-bottom, 2*d])
        boxes.append(dict(id=GROUP+1+len(rows)+len(boxes), name=name, primitive='box', pose=pose))
    if GROUP+len(rows)+len(boxes) >= 93200:
        raise ValueError('Hidden Passage authoring IDs exhausted')

    # Reuse the R9 False Customs captain's combat profile with a separate
    # identity. All groups share the same respawn delay on this map.
    _group(scene, GROUP, *SORN, 1.6, 1.6, 0., 'pirate_captain', 1, 7,
           'Captain Sorn', boss=True)
    zone['scenery'].extend(rows)
    zone['objects'].extend(boxes)
    return dict(entry=list(ENTRY), sorn=list(SORN), archive=list(ARCHIVE), group=GROUP)
