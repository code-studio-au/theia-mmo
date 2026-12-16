"""Place solitary Covenant wildlife and enemies between the authored encounters.

Use the same two-metre ground lattice as the editor. A shuffled hard-core
sample fills irregular patches without making lines of actors. The editor
must still project and collision-check every proposal before publication.
"""
from collections import Counter, defaultdict
import math
from pathlib import Path
import random

import numpy as np

from covenant_encounters import REGIONS, WILDLIFE, admitted_field
from covenant_ground import Ground, SITES
from covenant_library import read, write
from covenant_wilds import _exclusions, _reserve

# Half the R8 enemy roster per region, including the guards and ruins.
# Split the four odd rosters evenly between rounding up and rounding down.
TARGETS = {1: 7135, 2: 8315, 3: 8427, 4: 2598, 10: 5120, 11: 8315, 14: 7782}


def offsets(width, metres):
    extent = math.ceil(metres / 2)
    dz, dx = np.mgrid[-extent:extent+1, -extent:extent+1]
    return (dz*width + dx)[4*(dx*dx + dz*dz) < metres*metres]


def sample(mask, metres, rng):
    """Select a maximal set on the lattice. Leave a border for the flat stencil."""
    border = math.ceil(metres / 2)
    mask[:border] = mask[-border:] = False
    mask[:, :border] = mask[:, -border:] = False
    empty = mask.ravel()
    disk = offsets(mask.shape[1], metres)
    selected = []
    for centre in rng.permutation(np.flatnonzero(empty)).tolist():
        if empty[centre]:
            selected.append(centre)
            empty[centre + disk] = False
    return selected


def _neighbours(points):
    """Pairs close enough to affect one another during the spreading pass."""
    # Initial separation exceeds a 10 m cell diagonal even with jitter.
    # Five extra cells per side cover the desired gap and both 8 m moves.
    a, b = (points.T // 10).astype(int) + 5
    cells = np.full((a.max()+6, b.max()+6), -1, dtype=np.int32)
    cells[a, b] = np.arange(len(points))
    if np.count_nonzero(cells >= 0) != len(points):
        raise ValueError('Overlapping initial cells in field survey')
    x, z = np.mgrid[-5:6, -5:6]
    half = (x > 0) | ((x == 0) & (z > 0))
    hits = cells[a[:, None]+x[half], b[:, None]+z[half]]
    i, slot = np.where(hits >= 0)
    j = hits[i, slot]
    close = np.square(points[i]-points[j]).sum(axis=1) < 48**2
    return i[close], j[close]


def dispersed(clear, region, edge):
    """Place isolated scouts among alternating busy and quiet stretches."""
    rng = np.random.default_rng(78123451)
    # A broad, continuous variation in spacing keeps neighbouring locations
    # related without drawing rows, tile boundaries or little knots of mobs.
    radii = (16.2, 17.4, 20., 28.)
    border = math.ceil(max(radii)/2)
    clear = clear.copy()
    clear[:border] = clear[-border:] = False
    clear[:, :border] = clear[:, -border:] = False
    z, x = np.nonzero(clear)
    if not len(x):
        return []
    wave = np.sin(x*2/51 + np.sin(z*2/37)) + np.sin(z*2/59 + np.cos(x*2/57))
    band = np.zeros_like(region, dtype=np.uint8)
    band[z, x] = np.digitize(wave + .45*(edge[z, x] < 26), [.46, 1.16, 1.64])
    width = clear.shape[1]
    disks = [offsets(width, metres) for metres in radii]
    available = clear.ravel().copy()
    bands = band.ravel()
    chosen = []
    for cell in rng.permutation(z*width+x).tolist():
        if available[cell]:
            chosen.append(cell)
            available[cell+disks[bands[cell]]] = False

    # Separate close pairs symmetrically. Limit displacement and check every
    # new site against the original terrain, wildlife and road exclusions.
    z, x = np.divmod(chosen, width)
    zones = region[z, x]
    n = len(chosen)
    start = 2.*np.column_stack([x, z])+rng.uniform(-.42, .42, (n, 2))
    i, j = _neighbours(start)
    preferred = 23. + np.array([0., 0., 1., 5.])[bands[chosen]] + rng.uniform(-1., 1., n)
    gap = (preferred[i]+preferred[j])*.5
    points = start.copy()
    for _ in range(24):
        dx, dz = (points[i]-points[j]).T
        distance = np.hypot(dx, dz)
        push = np.maximum(0., gap-distance) / distance
        moves = [np.bincount(i, d*push, minlength=n)-np.bincount(j, d*push, minlength=n)
                 for d in (dx, dz)]
        trial = points + .32*np.column_stack(moves)
        u, v = np.rint(trial.T/2).astype(int)
        valid = clear[v, u] & (region[v, u] == zones) & (np.square(trial-start).sum(axis=1) <= 64)
        points[valid] = trial[valid]
    return points.round(2).tolist()


def thin(points, regions, targets):
    """Resolve the closest neighbours first, keeping the more isolated home."""
    surplus = Counter(regions)
    surplus.subtract(targets)
    if set(surplus) != set(targets) or min(surplus.values()) < 0:
        raise ValueError(f'Insufficient patrols in field survey {surplus}')
    cells = defaultdict(list)
    pressure = [0.] * len(points)
    pairs = []
    for i, (x, z) in enumerate(points):
        a, b = int(x//30), int(z//30)
        for u in range(a-1, a+2):
            for v in range(b-1, b+2):
                for j in cells.get((u, v), ()):
                    distance = math.dist(points[i], points[j])
                    if distance < 30:
                        pairs.append((distance, i, j))
                        pressure[i] += 30-distance
                        pressure[j] += 30-distance
        cells[a, b].append(i)
    removed = set()
    for distance, i, j in sorted(pairs):
        if i in removed or j in removed:
            continue
        eligible = [k for k in (i, j) if surplus[regions[k]]]
        if eligible:
            drop = max(eligible, key=pressure.__getitem__)
            removed.add(drop)
            surplus[regions[drop]] -= 1
        elif distance < 17:
            raise ValueError(f'Crowded field homes {points[i]} and {points[j]}')
    if any(surplus.values()):
        raise ValueError(f'Unresolved field survey surplus {surplus}')
    return removed


def clear_of_trunks(root):
    """Test the projected feet, which can move off the proposal lattice."""
    layer = read(root/'scenery'/read(root/'scenery/catalog.json')['regional_layer']['file'])
    x0, _, z0 = layer['origin']
    cells = defaultdict(list)
    for x, y, z, radius, height in layer['trunks']:
        margin = radius + .45
        x, z = x+x0, z+z0
        for i in range(math.floor((x-margin)/8), math.floor((x+margin)/8)+1):
            for j in range(math.floor((z-margin)/8), math.floor((z+margin)/8)+1):
                cells[i, j].append((x, y, z, margin, height))

    def clear(feet):
        x, y, z = feet
        return all(b > y+1.8 or b+h < y or math.hypot(x-a, z-c) >= margin
                   for a,b,c,margin,h in cells.get((math.floor(x/8), math.floor(z/8)), ()))
    return clear


def select_patrols(root, pilot):
    """Count the fixed encounters first. Thin only validated solo enemies."""
    zone = read(root/'realm.zone.json')
    report = read(pilot/'population-export.json')['population_export']
    enemies, animals = admitted_field(pilot, zone, report)
    mask = Ground(Path(zone['imported_terrain']['package'])).mask
    def region(entry):
        x, _, z = entry['feet']
        return int(mask[int(z//8), int(x//8)])
    fixed = len(report['enemy_spawns']) - len(enemies)
    goals = Counter(TARGETS)
    goals.subtract(region(row) for row in report['enemy_spawns'][:fixed])
    animal_ids = {g['id'] for g in zone['spawn_groups'] if g['creature'].startswith('theia.wildlife.')}
    homes = read(pilot/'field-enemies.json')
    slots = [i for i, home in enumerate(homes) if home[0] not in animal_ids]
    radii = report['field']['enemy_patrol_radii_metres']
    clear = clear_of_trunks(root)
    keep, mobile = [], []
    for i, radius, row in zip(slots, radii, report['enemy_spawns'][fixed:], strict=True):
        if radius and clear(row['feet']):
            keep.append(i)
            mobile.append(row)
    removed = thin([row['feet'][::2] for row in mobile], list(map(region, mobile)), goals)
    chosen = {slot for i, slot in enumerate(keep) if i not in removed}
    result = [row for i, row in enumerate(homes) if i in chosen or row[0] in animal_ids]
    if len(result) != len(animals) + sum(goals.values()):
        raise ValueError('Unexpected change to admitted animals or enemy totals')
    write(root/'scenery/field-enemies.json', result)
    print('Kept', len(chosen), 'roaming enemies and', len(animals), 'individual animals', flush=True)


def navigable(ground):
    # Recast's height span is bounded per padded tile. The other five
    # coast/peak contours failed the offline survey of the Covenant mesh.
    folded = {(2, 23), (3, 48), (7, 51), (36, 49), (51, 45)}
    suitable = np.ones(ground.samples.shape, dtype=bool)
    for j in range(64):
        for i in range(57):
            height = ground.samples[max(j*64-4, 0):j*64+69, max(i*64-4, 0):i*64+69]
            if (i, j) in folded or np.ptp(height) > 249:
                # Include the largest pursuit/patrol halo plus jitter.
                suitable[max(j*64-25, 0):j*64+90, max(i*64-25, 0):i*64+90] = False
    return suitable


def landscape(root, zone, ground):
    heights = ground.samples
    region = np.zeros(heights.shape, dtype=np.uint8)
    region[:-1, :-1] = ground.mask.repeat(4, 0).repeat(4, 1)
    edge = _exclusions(heights.shape, zone, SITES, read(root/'clearings.json'))
    dz, dx = np.gradient(heights, 2.)
    soil = (region != 0) & (heights > 6.5) & (dz*dz + dx*dx < .5**2)
    del dz, dx
    # Reject the footprints of buildings and exposed rocks. Reject the
    # immediate stem of a tree but retain the habitat beneath its canopy.
    layer = read(root/'scenery'/read(root/'scenery/catalog.json')['regional_layer']['file'])
    x0, _, z0 = layer['origin']
    for obj in layer['objects']:
        x, _, z = obj['center']
        w, _, d = obj['size']
        p = x+x0, z+z0
        _reserve(edge, p, p, .5 * math.hypot(w, d))
    trunks = np.asarray(layer['trunks'])
    if trunks.size:
        x, z = (trunks[:, 0]+x0)/2, (trunks[:, 2]+z0)/2
        for j in (-1, 0, 1):
            for i in (-1, 0, 1):
                a = np.rint(x).astype(int) + i
                b = np.rint(z).astype(int) + j
                hit = 4*((x-a)**2 + (z-b)**2) < (trunks[:, 3]+1.33)**2
                soil[b[hit], a[hit]] = False
    return region, soil, edge


def templates(zone):
    variants = defaultdict(list)
    for group in zone['spawn_groups']:
        rid = (group['id']-100000)//1000
        if rid not in REGIONS or not group['enabled']:
            continue
        _, _, kind, *rank = group.get('model', group['creature']).split('.')
        if len(rank) <= 1:
            variants[rid, kind].append((int(rank[0]) if rank else 0, group['id']))
    return variants


def field(root):
    zone = read(root/'realm.zone.json')
    ground = Ground(Path(zone['imported_terrain']['package']))
    region, soil, edge = landscape(root, zone, ground)
    rng = np.random.default_rng(19730203)
    eligible = soil & navigable(ground)
    animals = sample(eligible & (edge > 49.), 43., rng)
    clear = eligible & (edge >= 14.)
    separation = offsets(clear.shape[1], 8.)
    for home in animals:
        clear.ravel()[home + separation] = False
    enemies = dispersed(clear, region, edge)
    roll = random.Random(42817)
    variants = templates(zone)
    rows, distribution = [], Counter()
    for wildlife, choices in [(True, animals), (False, enemies)]:
        for choice in choices:
            if wildlife:
                j, i = divmod(choice, region.shape[1])
                x, z = (round(2*t+roll.uniform(-.68, .68), 2) for t in (i, j))
            else:
                x, z = choice
                i, j = round(x/2), round(z/2)
            rid = int(ground.mask[int(z//8), int(x//8)])
            if rid == 0 or rid != region[j, i]:
                continue
            y = round(ground(x, z), 4)
            town, low, high, *habitats = REGIONS[rid]
            distance = math.dist(SITES[town], (x, z))
            # Break up species in broad ecological patches, with overlap near
            # the edges. The upper reaches carry more dangerous characters.
            ridge = y > (155 if rid == 4 else 112)
            pocket = math.sin(.019*x + math.sin(z*.03)) + math.sin(.027*z)
            tier = 0 if distance < 340 or edge[j, i] < 28 else 2 if ridge or pocket > .8 else 1
            if wildlife:
                pool = WILDLIFE[rid].split()
                if ridge:
                    pool += [s for s in pool if s in ('goat', 'reindeer')]
                elif tier == 1:
                    pool += [s for s in pool if s in ('deer', 'boar', 'squirrel')]
                species = roll.choice(pool)
                level = 0
            else:
                species = roll.choice(habitats[tier].split())
                grade = min(1., .4*tier + min(.4, distance/3400.) + roll.uniform(-.2, .2))
                level = max(low, round(low+(high-low)*grade))
            options = variants[rid, species]
            # Some rare species are represented only in the named camps.
            if not options:
                species = roll.choice([s for s in habitats[tier].split() if variants[rid, s]])
                options = variants[rid, species]
            _, group = min(options, key=lambda choice: abs(choice[0]-level))
            rows.append([group, x, y, z])
            distribution[rid, 'animals' if wildlife else 'enemies'] += 1
    print('Field proposals', sorted(distribution.items()), flush=True)
    rows.sort(key=lambda row: (int(row[1]//128), int(row[3]//128)))
    write(root/'scenery/field-enemies.json', rows)


if __name__ == '__main__':
    import sys
    field(Path(sys.argv[1]).resolve())
