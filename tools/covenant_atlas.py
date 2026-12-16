"""Render the Seven Roads chart from the terrain and authored travel network.

The source grid has two-metre spacing. Paint at the region mask's eight-metre
spacing, then ink shorelines, woodland, settlements and roads at four metres
per pixel. The client owns hover borders, landmark names, pins and compass north.
"""
import math
from pathlib import Path
from random import Random
import shutil

import numpy as np
from PIL import Image, ImageDraw

from covenant_ground import DRAFT
from covenant_library import read, write
from covenant_wilds import CLIMATE, _field


# The first seven remain visible on the map. The side list brings up a single
# outlying pin at a time, including close neighbours around Stoneford.
PLACES = {
    'millhaven': ('Millhaven', 'Granary, farm lanes and the start of the freight road.'),
    'stoneford': ('Stoneford', 'Cross the stone bridge for the inn, market and freight yard.'),
    'valecrown': ('Valecrown', 'Find the public records and the quartermaster on Royal Avenue.'),
    'orndal': ('Orndal', 'The Copper Road climbs to the forge and the shift foreman.'),
    'greenward': ('Boughstead', 'The Greenward orchard village. Find Nivelle on the healer’s rounds.'),
    'canopy': ('Ridgewatch', 'Game hall and infirmary above the Canopy Marches.'),
    'treaty': ('Border Pass', 'Lamps for the northbound wagons in the Treaty Marches.'),
    'valecrown_trail': ('North Stores', 'The night baker keeps a fire for the watch.'),
    'orndal_trail': ('Old Mine', 'The tool keeper tends the abandoned entrance.'),
    'greenward_trail': ('Orchard Press', 'The last fruit carts come in at dusk.'),
    'canopy_trail': ('Slate Shelf', 'A washed spur above the hauling track. Wolves to the east.'),
    'treaty_trail': ('Parley Camp', 'Drivers and porters share supper at the end of the lamp road.'),
    'quarry': ('Greyfall Quarry', 'Take the work track east from Stoneford to the pit head.'),
}

WARDS = {
    'Westgate Exchange': 'Gareth keeps the horses ready for the dispatch riders at Valecrown’s west gate.',
    'Coppersmith Row': 'Find Artin and Della among the coppersmiths and glass workers north of Westgate.',
    'The Weighhouse': 'Ration clerks and cloth factors count each load on the southern road.',
    'Court of Petitions': 'The court usher takes petitions in the northwestern courtyard.',
    'The Collegium': 'Copyists and examiners tend the public records off the Royal promenade.',
    'Garrison Green': 'The eastern drill ground supplies the watch and feeds the garrison.',
}


def outlying_places(scene):
    from covenant_estates import DESCRIPTIONS
    for site in scene.waysides:
        if site.get('big'):
            approach = 'Inland track' if site['inland'] else 'Short track'
            text = f"{DESCRIPTIONS[site['landmark']]} {approach} from {site['road']}."
            yield dict(name=site['title'], description=text, xz=[site['x'], site['z']], major=False)
    # The first member of each crew stands at the entrance to their district.
    marked = set()
    for district, x, z, _ in getattr(scene, 'capital_people', []):
        if district not in marked:
            marked.add(district)
            yield dict(name=district, description=WARDS[district], xz=[x, z], major=False)


def estate_signs(image, sites):
    """Small roof and broken arch signs at the ends of surveyed tracks."""
    draw = ImageDraw.Draw(image)
    ink, stone, light = (44, 36, 27), (159, 152, 124), (255, 223, 155)
    for site in sites:
        if not site.get('big'):
            continue
        x, z = round(site['x']/4), round(site['z']/4)
        if site['landmark'] in ('abbey', 'barrows'):
            draw.polygon([(x-6, z+5), (x-6, z-4), (x-2, z-7), (x, z-4), (x+2, z-5),
                          (x+6, z-4), (x+6, z+5)], fill=stone, outline=ink)
            draw.rectangle((x-2, z, x+2, z+5), fill=ink)
            draw.pieslice((x-2, z-3, x+2, z+2), 180, 360, fill=ink)
            draw.line((x-5, z-3, x-5, z+3), light)
        else:
            draw.rectangle((x-5, z-2, x+5, z+5), fill=light, outline=ink)
            draw.rectangle((x-1, z+1, x+1, z+5), fill=ink)
            draw.polygon([(x-7, z-1), (x, z-8), (x+7, z-1)], fill=(147, 72, 45), outline=ink)
            draw.line((x-4, z-3, x, z-7), light)


def _wash(field, radius):
    """Feather continuous colour fields across neighbouring relief and regions."""
    source = Image.fromarray(np.asarray(field, dtype='f'))
    step = tuple(max(1, round(x / radius)) for x in source.size)
    return np.asarray(source.resize(step, Image.Resampling.BILINEAR)
                      .resize(source.size, Image.Resampling.BICUBIC))


def watchfires(image,camps):
    # A red pennant at the edge of the camp. Keep the centre visible for
    # the destination pin and share exactly the same chart coordinates.
    draw=ImageDraw.Draw(image)
    for camp in camps:
        x,z=(round(v/4) for v in camp['xz'])
        draw.ellipse((x-5,z-5,x+5,z+5),(240,209,152),outline=(53,30,25),width=2)
        draw.line((x-4,z,x-4,z-14),(51,28,23),3)
        draw.polygon([(x-4,z-16),(x+10,z-16),(x+6,z-12),(x+10,z-8),(x-4,z-8)],
                     fill=(179,50,41),outline=(59,25,24))
        draw.point((x,z-12),(245,209,137))


def _palette(level, colours):
    stops, values = zip(*colours)
    return np.stack([np.interp(level, stops, channel).astype('f')
                     for channel in zip(*values)], axis=-1)


def _mix(base, pigment, amount):
    base += (np.asarray(pigment, dtype='f') - base) * np.clip(amount, 0, 1)[..., None]


def _relief(ground):
    mask = ground.mask
    height = ground.samples[2::4, 2::4]
    # Use the same broad weather, soil and coppice fields as the in-world stands.
    rng = np.random.default_rng(120826)
    weather, coppice, light, soil = [_field(mask.shape, span, rng) for span in (31, 9, 4, 14)]
    climate = np.zeros((max(CLIMATE) + 1, 4), dtype='f')
    for rid, settings in CLIMATE.items():
        climate[rid] = settings
    climate[0] = .06, 175, 12, .82
    cover, limit, _, firs = [_wash(layer, 15) for layer in climate[mask].transpose(2, 0, 1)]
    dz, dx = np.gradient(height, 8)
    slope = np.hypot(dx, dz)
    drought = np.clip((height - limit + 60) / 60, 0, 1)
    trees = np.clip(cover + weather * .27 + coppice * .39 + light * .18
                    - drought * .55 - slope * .43 - dx * .17, 0, 1)
    trees *= np.clip((height - 5) / 14, 0, 1)
    pines = np.clip(firs + soil * .32 + drought * .4 + slope * .23, 0, 1)

    broad = _wash(height, 9)
    bz, bx = np.gradient(broad, 8)
    ridge = np.tanh((height - broad) / 4)
    lightness = (.30 * np.tanh((dx + dz) * 5)
                 + .49 * np.tanh((bx + bz) * 4) + .21 * ridge)
    level = height + 12 * weather + 8 * soil + 4 * light
    land = _palette(level, [
        (-10, (235, 204, 138)), (25, (169, 166, 94)), (62, (191, 179, 102)),
        (120, (153, 147, 86)), (187, (183, 150, 96)), (258, (190, 156, 111)),
        (349, (148, 139, 126)), (455, (163, 164, 157)), (555, (216, 210, 191))])
    _mix(land, (106, 141, 84), _wash((mask == 10) | (mask == 11), 25) * .53)
    _mix(land, (203, 155, 76), _wash(mask == 3, 23) * .42)
    _mix(land, (68, 106, 70), trees * .97)
    _mix(land, (46, 85, 75), pines * trees * .66)
    _mix(land, (83, 68, 57), np.clip(slope - .12, 0, .68) * .73)
    _mix(land, (242, 232, 201), (height + ridge * 51 + light * 9 - 371) / 113)
    _mix(land, (36, 47, 54), -lightness * .84)
    _mix(land, (255, 227, 161), lightness * .68)
    # Lightly bitten contours and rock hatching give the shaded slopes a fine edge.
    contour = abs((height + 10) % 20 - 10)
    edge = np.clip(1 - contour / (.05 + slope * 4.2), 0, 1)
    land -= (edge * np.clip(slope * 65, 0, 26))[..., None]
    land += (light * 3 + soil * 4 + ridge * 7)[..., None]

    # Coastline, parallel chart soundings and a lighter wash in shallow bays.
    water = height < .35
    shore = _wash(~water, 18)
    shoal = _wash(~water, 47)
    sea = _palette(shoal + shore * .7 + .03 * weather + .02 * coppice, [
        (-.1, (29, 53, 71)), (.1, (36, 77, 96)), (.4, (49, 111, 124)),
        (.82, (87, 154, 149)), (1.24, (159, 183, 157))])
    for limit, width in ((.19, .018), (.34, .026)):
        _mix(sea, (214, 225, 185), (1 - abs(shore - limit) / width) * .44)
    surf = _wash(water, 2)
    _mix(land, (255, 221, 146), surf * 4.1)
    _mix(sea, (237, 220, 166), np.clip(.92 - surf, 0, 1) * 2.5)
    base = np.where(water[..., None], sea, land)
    base += rng.normal(0, 2.4, mask.shape).astype('f')[..., None]
    image = Image.fromarray(base.clip(0, 255).astype('uint8'))
    return image.resize((image.width * 2, image.height * 2), Image.Resampling.BICUBIC), trees, pines


def _symbols(image, ground, trees, pines):
    pen = ImageDraw.Draw(image, 'RGBA')
    r = Random(4247)
    h = ground.samples[2::4, 2::4]
    # Short wind lines at sea in groups, never over the coast.
    for _ in range(2800):
        x, y = r.randrange(14, image.width - 32), r.randrange(12, image.height - 12)
        if h[y // 2 - 4:y // 2 + 4, x // 2 - 6:x // 2 + 14].max() >= .35:
            continue
        for v in range(r.randint(1, 3)):
            u, length = x + r.randint(-6, 6), r.randint(4, 19)
            pen.line((u, y + 3*v, u + length, y + 3*v), fill=(189, 221, 207, 55))
    # Seeded groups of small tree signs aligned with the woodland shading.
    for y in range(6, image.height - 5, 6):
        for x in range(6, image.width - 6, 7):
            a, b = x + r.randint(-3, 3), y + r.randint(-2, 2)
            i, j = b // 2, a // 2
            if r.random() > float(trees[i, j]) ** 1.7 * .8:
                continue
            tall = r.random() < pines[i, j]
            size = r.randint(6, 10) if tall else r.randint(4, 7)
            top = b - size
            tint = r.randrange(-7, 15)
            pen.ellipse((a - 1, b - 2, a + 5, b + 1), fill=(19, 38, 33, 87))
            if tall:
                pen.polygon([(a, top), (a - 3, b - 2), (a + 3, b - 2)],
                            fill=(29, 56, 49, 195))
                pen.line((a, top, a - 2, b - 3), fill=(143+tint, 158+tint, 94, 186))
                pen.line((a, b - 2, a, b), fill=(30, 46, 36, 180))
            else:
                pen.ellipse((a - 3, top, a + 3, b), fill=(42, 74, 49, 165))
                pen.arc((a - 3, top, a + 2, b - 1), 164, 272,
                        fill=(172+tint, 180+tint, 87, 168), width=2)


def _ink_routes(image, zone):
    pen = ImageDraw.Draw(image, 'RGBA')
    # Flowing water and the two cuts irrigating Millhaven.
    for x, z, rx, rz in [(1176, 3664, 30, 20), (1465, 3629, 21, 20)]:
        pen.ellipse(((x-rx)/4, (z-rz)/4, (x+rx)/4, (z+rz)/4),
                    fill=(46, 125, 154), outline=(212, 210, 150))
    roads = []
    for path in zone['paths']:
        points = [(round(x/4), round(z/4)) for x, _, z in path['points']]
        if path['kind'] == 'stream':
            for width, ink in ((7, (52, 75, 66)), (5, (60, 146, 167)), (1, (163, 212, 205))):
                pen.line(points, ink, width, joint='curve')
        elif path['kind'] == 'road':
            roads.append((points, 4 if path['width_metres'] >= 5 else 3))
    for extra, colour in ((5, (42, 41, 28, 57)), (2, (72, 52, 38, 230)),
                          (0, (231, 166, 79)), (-2, (255, 223, 142))):
        for points, width in roads:
            pen.line(points, colour, width + extra, joint='curve')


def _compass(image):
    pen = ImageDraw.Draw(image, 'RGBA')
    # The chart rose sits offshore, away from all named locations and routes.
    x, y = 287, 1251
    gold, bronze = (244, 210, 133, 223), (157, 104, 53, 239)
    ink = (16, 39, 55, 230)

    def point(turn, radius):
        angle = turn * math.tau / 32
        return round(x + radius*math.sin(angle)), round(y - radius*math.cos(angle))

    for i in range(0, 32, 2):
        pen.line([point(i, 69), point(i, 120)], (235, 188, 113, 57))
    for radius, width, colour in [(72, 2, gold), (66, 2, gold), (53, 1, bronze), (49, 1, gold)]:
        pen.ellipse((x-radius, y-radius, x+radius, y+radius), outline=colour, width=width)
    for i in range(32):
        pen.line([point(i, 65), point(i, 70)], fill=gold)
    for i in [2, 6, 10, 14, 18, 22, 26, 30, 4, 12, 20, 28, 0, 8, 16, 24]:
        radius = 98 if i % 8 == 0 else 66 if i % 4 == 0 else 49
        length = 19 if i % 8 == 0 else 12
        tip = point(i, radius)
        pen.polygon([(x, y), point(i-4, length), tip], fill=gold, outline=ink)
        pen.polygon([(x, y), point(i+4, length), tip], fill=bronze, outline=ink)
    pen.ellipse((x-11, y-11, x+11, y+11), fill=ink, outline=gold, width=2)
    pen.ellipse((x-5, y-5, x+5, y+5), fill=gold)


def atlas(zone, ground, sites, out: Path, scene=None):
    source = DRAFT / 'map'
    dest = out / 'map'
    dest.mkdir(parents=True, exist_ok=True)
    meta = read(source / 'overview.json')
    terrain = zone['imported_terrain']
    positions = dict(sites, quarry=(3603, 4726))
    meta.update(title='Covenant • The Seven Roads', terrain_identity=terrain['identity'],
                entry_pitch_degrees=12,
                regions=terrain['regions']['map']['names'], bounds=terrain['bounds'],
                landmarks=[dict(name=name, description=text, xz=positions[key],
                                major=not key.endswith('_trail') and key != 'quarry')
                           for key, (name, text) in PLACES.items()])
    image, trees, pines = _relief(ground)
    if scene is not None:
        from covenant_minimap import local_chart
        watchfires(image,getattr(scene,'camps',[]))
        meta["local_chart_sha256"] = local_chart(image.copy(),scene,dest)
        waymarks = [
            ("Millhaven to Stoneford freight road", "yard", "The Halfway Yard",
             "Relief wagons load here while the mill teams rest. Look east for the toll post."),
            ("The Copper Road", "bronze", "The First Shift",
             "The statue faces the road to Orndal. Miners touch the stone when they take a first shift."),
            ("The Glade Road", "root", "The Listening Tree",
             "Porters leave the names of missing friends under its roots before they head south."),
        ]
        for road, stop, title, description in waymarks:
            site = next(p for p in scene.waysides if p['road']==road and p['landmark']==stop)
            meta['landmarks'].append(dict(name=site.get('title', title), description=description,
                                          xz=[site['x'],site['z']], major=False))
        for camp in getattr(scene,'camps',[]):
            description=f"{camp['boss']} · Level {camp['level']} boss. {camp['story']}"
            meta['landmarks'].append(dict(name=camp['name'],description=description,
                                          xz=camp['xz'],major=False))
        meta['landmarks'].extend(outlying_places(scene))
    _symbols(image, ground, trees, pines)
    _ink_routes(image, zone)
    if scene is not None:
        estate_signs(image,scene.waysides)
        watchfires(image,getattr(scene,'camps',[]))
    _compass(image)
    image.convert('RGBA').save(dest / 'overview.png')
    if (dest / 'overview.png').stat().st_size > 8 * 1024**2:
        raise ValueError('Covenant atlas exceeds the client chart byte limit')
    shutil.copyfile(source / 'regions.png', dest / 'regions.png')
    write(dest / 'overview.json', meta)
