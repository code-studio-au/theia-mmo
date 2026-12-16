"""Orthographic headshots and inspection sheets using the exported GLB skins themselves."""
from io import BytesIO
from math import sin, cos, radians

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from covenant_foes import OUT, PEOPLE, CREATURES, WILDLIFE, FAUNA
from verify_synty_character import read, skin, accessor, tracks, world, deformed

# Portrait focus, frame width (m), yaw and elevation (degrees), vertical offset (m).
PORTRAITS = {
    'goblin': ('Eyes', .68, 16, 3, -.055),
    'goblin_chief': ('Eyes', .90, 16, 4, .045),
    'pirate': ('Eyes', .56, 17, 4, -.06),
    'pirate_captain': ('Eyes', .78, 17, 4, .01),
    'skeleton': ('Eyes', .55, 17, 3, -.04),
    'werewolf': ('Eyes', .96, 14, 3, -.02),
    'witch': ('Eyes', .79, 16, 2, .005),
    'dark_elf': ('Eyes', .6, 18, 3, -.045),
    'giant': ('Eyes', 1.26, 15, 4, -.12),
    'troll': ('Eyes', 1.09, 20, 3, -.10),
    'demon': ('Eyes', 1.45, 17, 3, .01),
    'zombie': ('Eyes', 1.13, 16, 2, -.095),
    'golem': ('RigHead', 1.64, 15, 8, -.07),
    'treant': ('RigHead', 2.23, 10, 4, -.03),
    'spider': ('RigHead', 1.03, 14, 20, .02),
    'dragon': ('RigHead', 1.25, 22, 8, .01),
    'cobra': ('RigHead', 1.19, 18, 5, -.02),
    'magma': ('RigHead', 1.46, 15, 4, -.03),
    'bat': ('RigMain', .75, 13, 5, .06),
    'bee': ('RigHead', 1.17, 18, 10, .055),
    'deer': ('Head_M', 1.16, 27, 4, .09),
    'boar': ('Head_M', .95, 27, 8, -.02),
    'goat': ('Head_M', .52, 24, 5, .005),
    'hen': ('Head_M', .32, 42, 4, -.04),
    'sheep': ('Head_M', .50, 28, 2, -.025),
    'squirrel': ('Head_M', .22, 34, 8, 0.),
    'reindeer': ('Head_M', 1.20, 14, 6, .02),
}


def raster(vertices, faces, uv, texture, size):
    # Orthographic barycentric interpolation. Cull back faces using winding, like
    # the exported single-sided material. The facing test precedes the Y flip.
    depth = np.full((size, size), -np.inf)
    y, x = np.mgrid[:size, :size] / size - .5
    radius = np.hypot(x + .04, y + .07)
    glow = np.clip(1. - 2. * radius, 0., 1.)
    rgb = np.array([13., 17., 24.]) + glow[:, :, None] * np.array([40., 59., 77.])
    a, b, c = vertices[faces].transpose((1, 0, 2))
    normal = np.cross(b - a, c - a)
    normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-12)
    key = np.maximum(0., normal @ [-.53, .65, .54])
    fill = np.maximum(0., normal @ [.49, .20, .85])
    rim = np.maximum(0., normal @ [.63, .56, -.54]) ** 2
    light = .57 + key[:, None] * [.57, .54, .49] + fill[:, None] * [.13, .17, .22]
    shine = rim[:, None] * [79., 119., 142.]
    screen = vertices.copy()
    screen[:, 1] *= -1
    screen[:, :2] += size / 2.
    a, b, c = screen[faces].transpose((1, 0, 2))
    lo = np.maximum(np.floor(np.minimum(np.minimum(a, b), c)[:, :2]).astype(int), 0)
    hi = np.minimum(np.ceil(np.maximum(np.maximum(a, b), c)[:, :2]).astype(int), size)
    for i in np.flatnonzero((normal[:, 2] > 0.) & (hi > lo).all(axis=1)):
        x0, y0 = lo[i]
        x1, y1 = hi[i]
        u, v = b[i] - a[i], c[i] - a[i]
        det = u[0] * v[1] - u[1] * v[0]
        if abs(det) < 1.e-7:
            continue
        x = np.arange(x0, x1) + .5 - a[i, 0]
        y = np.arange(y0, y1)[:, None] + .5 - a[i, 1]
        s = (x * v[1] - y * v[0]) / det
        t = (y * u[0] - x * u[1]) / det
        z = a[i, 2] + s * u[2] + t * v[2]
        view = depth[y0:y1, x0:x1]
        visible = (s >= 0) & (t >= 0) & (s + t <= 1) & (z > view)
        if not visible.any():
            continue
        view[visible] = z[visible]
        ta, tb, tc = uv[faces[i]]
        coords = ta + s[visible, None] * (tb - ta) + t[visible, None] * (tc - ta)
        ix, iy = ((coords % 1.) * texture.shape[1::-1]).astype(int).T
        rgb[y0:y1, x0:x1][visible] = texture[iy, ix] * light[i] + shine[i]
    return Image.fromarray(np.clip(rgb, 0., 255.).astype(np.uint8))


def render(path, pose='Idle', moment=0., portrait=True, size=192):
    doc, binary = read(path)
    animation = next(a for a in doc['animations'] if a['name'] == pose)
    curves = tracks(doc, binary, animation)
    matrices = world(doc, curves, max(t[-1] for _, _, t, _, _ in curves) * moment)
    points = deformed(doc, skin(doc, binary, len(doc['skins'][0]['joints'])), matrices)
    primitive = doc['meshes'][0]['primitives'][0]
    uv = accessor(doc, binary, primitive['attributes']['TEXCOORD_0'])
    faces = accessor(doc, binary, primitive['indices']).reshape((-1, 3))
    view = doc['bufferViews'][doc['images'][0]['bufferView']]
    start = view['byteOffset']
    texture = np.asarray(Image.open(BytesIO(binary[start:start+view['byteLength']])).convert('RGB'))
    focus, width, yaw, pitch, offset = PORTRAITS[path.stem]
    if not portrait:
        yaw, pitch = 23., 10.
    a, b = radians(yaw), radians(pitch)
    camera = np.array([[cos(a), 0., -sin(a)], [-sin(a)*sin(b), cos(b), -cos(a)*sin(b)],
                       [sin(a)*cos(b), sin(b), cos(a)*cos(b)]])
    projected = points @ camera.T
    if portrait:
        center = matrices[next(i for i, n in enumerate(doc['nodes']) if n['name'] == focus)][:3, 3]
        projected -= camera @ center
        projected[:, 1] -= offset
    else:
        projected -= .5 * (projected.min(0) + projected.max(0))
        width = max(np.ptp(projected[:, :2], axis=0)) * 1.1
    scale = 3 if portrait else 2
    image = raster(projected * (size * scale / width), faces, uv, texture, size * scale).convert('RGBA')
    if portrait:
        y, x = np.mgrid[:size*scale, :size*scale] / scale - size / 2.
        image.putalpha(Image.fromarray((np.hypot(x, y) < 89.).astype(np.uint8) * 255))
    return image.resize((size, size), Image.Resampling.LANCZOS).filter(
        ImageFilter.UnsharpMask(radius=.7, percent=65, threshold=4))


def sheet(directory, label='portraits', pose='Idle', moment=0.):
    head = label == 'portraits'
    size = 192 if head else 300
    animals = WILDLIFE if directory == FAUNA else [*PEOPLE, *CREATURES]
    cols = 4 if directory == FAUNA else 5
    rows = (len(animals) + cols - 1) // cols
    image = Image.new('RGB', (cols * size, rows * (size + 20)), (9, 12, 16))
    for index, species in enumerate(animals):
        crop = render(directory / (species + '.glb'), pose, moment, head, size)
        if head:
            crop.save(directory / (species + '.png'))
        x, y = index % cols * size, index // cols * (size + 20)
        image.paste(crop, (x, y), crop)
        ImageDraw.Draw(image).text((x + 8, y + size + 3), species, fill='white')
    image.save(directory / (label + '.jpg'), quality=95)


if __name__ == '__main__':
    sheet(OUT)
    sheet(OUT, 'bodies')
    sheet(OUT, 'attack', 'Attack', .5)
