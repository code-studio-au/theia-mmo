#!/usr/bin/env python3
"""Audit the scenery and admitted populations of a local Covenant realm by map region."""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re

from PIL import Image

from covenant_library import read, write

ROLES = ('Canopy', 'Undergrowth', 'Rock', 'Deadwood', 'Structures', 'Other scenery')


def role(row):
    """Classify prefab stems independently of broad editor categories such as Props."""
    stem = Path(row['prefab']).stem.lower().replace('-', '_')
    if (stem.startswith('sm_bld_') or 'tree_house' in stem or 'base_paving' in stem
            or 'mine_tunnel' in stem or row['category'] in ('Buildings', 'Castle', 'Bridges')):
        return 'Structures'
    if 'stump' in stem or ('dead' in stem and 'tree' in stem) or re.search(r'(?:tree|_)_?log(?:_|$)', stem):
        return 'Deadwood'
    if (('tree' in stem and 'street' not in stem) or re.fullmatch(r'sm_env_pine_\d+', stem)
            or row['category'] in ('Trees', 'Meadow trees', 'Pine trees')):
        return 'Canopy'
    if re.search(r'boulder|basalt|cliff|pebble|rock|rubble|crystal|_ore_', stem):
        return 'Rock'
    if re.search(r'bush|moss|fern|grass|flower|reed|mushroom|lilypad|shrub|crop|undergrowth|_plant_|cabbage', stem):
        return 'Undergrowth'
    return 'Other scenery'


def nature_biome(row):
    """The POLYGON Nature Biomes product line is a subset of the Biomes folder."""
    return 'naturebiomes_' in Path(row['archive']).name.lower()


def pack_label(pack):
    return pack.removesuffix(' Pack').replace('Alpine Mountian', 'Alpine Mountain')


def model_label(row):
    return re.sub(r'^(?:Env|Bld|Prop|Veh|Generic) ', '', row['name'])


class Regions:
    def __init__(self, terrain, path):
        regions = terrain['regions']
        chart = regions['map']
        if chart['terrain_identity'] != terrain['identity'] or chart['bounds'] != terrain['bounds']:
            raise ValueError('Region mask and imported terrain do not match')
        self.names = {r['id']: r['name'] for r in chart['names']}
        self.styles = {i: regions['biomes'].get(str(i), terrain['style']['biome']) for i in self.names}
        self.reverse = chart['north_positive_z']
        self.width, self.height = chart['size']
        (self.x0, self.z0), (self.x1, self.z1) = chart['bounds']
        with Image.open(path) as image:
            if image.size != (self.width, self.height):
                raise ValueError('Region mask dimensions differ from the editor map')
            self.pixels = image.getchannel(0).tobytes()
        offset = 0
        for region, run in chart['runs']:
            if (region and region not in self.names or not 0 < run <= len(self.pixels) - offset
                    or self.pixels[offset:offset+run] != bytes([region]) * run):
                raise ValueError('Region mask pixels differ from the editor map')
            offset += run
        if offset != len(self.pixels):
            raise ValueError('Incomplete region mask')
        self.dx = (self.x1 - self.x0) / self.width
        self.dz = (self.z1 - self.z0) / self.height
        self.area = {r: count * self.dx * self.dz / 1e6 for r, count in Counter(self.pixels).items()}

    def at(self, x, z):
        if not self.x0 <= x <= self.x1 or not self.z0 <= z <= self.z1:
            raise ValueError(f'Placement outside the terrain at ({x}, {z})')
        # Flipping north in the game map also reverses the east-west axis.
        u, v = (self.x1-x, self.z1-z) if self.reverse else (x-self.x0, z-self.z0)
        col, row = min(self.width-1, int(u/self.dx)), min(self.height-1, int(v/self.dz))
        return self.pixels[row * self.width + col]


def placement_counts(out, zone, regions):
    catalog = read(out / 'scenery/catalog.json')
    assets = {a['id']: a for a in catalog['assets']}
    models = {}
    with (out / 'placements.csv').open(encoding='utf-8', newline='') as stream:
        for row in csv.DictReader(stream):
            key = row['scenery_id']
            if (key in models or key not in assets or assets[key]['file'] != row['catalogue_file']
                    or assets[key]['source']['archive_sha256'] != row['archive_sha256']):
                raise ValueError(f'Model attribution mismatch for {key}')
            models[key] = dict(row, role=role(row), nature_biomes=nature_biome(row))
    ref = catalog['regional_layer']
    if ref['file'] != ref['sha256'] + '.layer.json' or not re.fullmatch('[a-f0-9]{64}', ref['sha256']):
        raise ValueError('Invalid regional layer reference')
    data = (out / 'scenery' / ref['file']).read_bytes()
    if len(data) != ref['bytes'] or sha256(data).hexdigest() != ref['sha256']:
        raise ValueError('Regional layer does not match the catalogue')
    layer = json.loads(data)
    if (layer['schema'] != 1 or layer['terrain_identity'] != zone['imported_terrain']['identity']
            or layer['origin'] != zone['origin']):
        raise ValueError('Regional layer belongs to another map or origin')
    # Draft placements are global. The layer stores additional local transforms.
    draft, extra = defaultdict(Counter), defaultdict(Counter)
    for obj in zone['scenery']:
        x, _, z = obj['position']
        draft[regions.at(x, z)][obj['asset']] += 1
    x0, _, z0 = zone['origin']
    ids = layer['assets']
    for index, x, _, z, _, _ in layer['instances']:
        if type(index) is not int or not 0 <= index < len(ids):
            raise ValueError(f'Unknown layer index {index}')
        extra[regions.at(x + x0, z + z0)][ids[index]] += 1
    actual = Counter()
    for group in (draft, extra):
        for counts in group.values():
            actual.update(counts)
    expected = Counter({k: int(row['placed']) for k, row in models.items()})
    if actual != expected:
        raise ValueError(f'Placement totals disagree with placements.csv for {list(actual-expected) + list(expected-actual)}')
    return models, draft, extra


def inhabitants(out, zone, regions):
    path = out / 'playtest/population-export.json'
    if not path.is_file():
        return {}
    population = read(path)['population_export']
    groups = {g['id']: g for g in zone['spawn_groups'] if g.get('model')}
    result = {r: dict(wildlife=Counter(), enemies=Counter(), bosses=[]) for r in regions.names}
    for item in population['wildlife']:
        x, _, z = item['feet']
        result[regions.at(x, z)]['wildlife'][item['kind']] += 1
    for item in population['enemy_spawns']:
        group = groups[item['group']]
        x, _, z = item['feet']
        row = result[regions.at(x, z)]
        _, _, species, _, *boss = group['model'].split('.')
        row['enemies'][species] += 1
        if boss:
            row['bosses'].append(group['name'])
    return result


def breakdown(counts, models, field):
    result = {}
    for key, number in counts.items():
        group = result.setdefault(models[key][field], dict(placed=0, models=0))
        group['placed'] += number
        group['models'] += 1
    return result


def examples(counts, totals, models):
    """Highlight disproportionately local models without favouring singleton props."""
    result = {}
    for category in ROLES:
        ids = [k for k in counts if models[k]['role'] == category]
        if not ids:
            continue
        n = sum(counts[k] for k in ids)
        pool = sum(v for k, v in totals.items() if models[k]['role'] == category)
        key = max(ids, key=lambda k: (counts[k] * pool - totals[k] * n, counts[k], k))
        result[category] = dict(id=key, name=model_label(models[key]), pack=models[key]['pack'],
                                placed=counts[key], local_share=counts[key] / n, overall_share=totals[key] / pool)
    return result


def review_note(counts, models):
    """Surface measured repetition for a field check. Thresholds are editorial."""
    choices = []
    for category in ROLES[:3]:
        group = Counter({k: n for k, n in counts.items() if models[k]['role'] == category})
        if not group:
            return f'No {category.lower()} placements were recorded.'
        packs = Counter()
        for key, number in group.items():
            packs[models[key]['pack']] += number
        pack, largest = packs.most_common(1)[0]
        share = largest / group.total()
        if share >= .8 and largest >= 250:
            choices.append((share, largest, category, pack))
    if choices:
        share, _, category, pack = max(choices)
        check = {'Rock': 'Compare rock profiles along trails.',
                 'Canopy': 'Check neighbouring stands for repeated silhouettes.',
                 'Undergrowth': 'Compare ground cover beside roads and in clearings.'}
        return f'{pack_label(pack)} supplies {share:.0%} of {category.lower()} placements. {check[category]}'
    return ''


def biome_review(out: Path):
    out = Path(out)
    zone = read(out / 'realm.zone.json')
    regions = Regions(zone['imported_terrain'], out / 'map/regions.png')
    models, draft, extra = placement_counts(out, zone, regions)
    residents = inhabitants(out, zone, regions)
    counts = {r: draft[r] + extra[r] for r in [*regions.names, 0]}
    totals = Counter()
    for rid in regions.names:
        totals.update(counts[rid])
    report = dict(placed=totals.total(), models=len(totals), unassigned=counts[0].total(),
                  packs=breakdown(totals, models, 'pack'), roles=breakdown(totals, models, 'role'),
                  nature_biomes=sorted({models[k]['pack'] for k in totals if models[k]['nature_biomes']}),
                  biome_roles=breakdown({k: n for k, n in totals.items() if models[k]['nature_biomes']},
                                        models, 'role'),
                  regions={})
    rows = []
    for rid, local in counts.items():
        name = regions.names.get(rid, 'Unassigned')
        style = regions.styles.get(rid, '')
        if rid:
            report['regions'][rid] = dict(name=name, terrain=style, area_km2=regions.area[rid],
                models=len(local), placed=local.total(), draft=draft[rid].total(), layer=extra[rid].total(),
                packs=breakdown(local, models, 'pack'), roles=breakdown(local, models, 'role'),
                categories=breakdown(local, models, 'category'), population=residents.get(rid),
                examples=examples(local, totals, models), note=review_note(local, models))
        for key in sorted(local, key=lambda k: (models[k]['role'], -local[k], k)):
            row = models[key]
            rows.append(dict(zone_id=rid, zone=name, terrain=style, role=row['role'], category=row['category'],
                pack=row['pack'], nature_biomes=int(row['nature_biomes']), name=row['name'], alias=row['alias'],
                placed=local[key], draft=draft[rid][key], layer=extra[rid][key], realm_placed=row['placed'],
                scenery_id=key, prefab=row['prefab'], archive=row['archive'],
                archive_sha256=row['archive_sha256'], catalogue_file=row['catalogue_file']))
    with (out / 'biomes.csv').open('w', encoding='utf-8', newline='') as stream:
        table = csv.DictWriter(stream, fieldnames=rows[0].keys())
        table.writeheader()
        table.writerows(rows)
    write(out / 'biomes.json', report)
    (out / 'biomes.html').write_text(page(out, report), encoding='utf-8')
    return report


STYLE = """
*{box-sizing:border-box}body{margin:auto;padding:3rem 4vw;max-width:1440px;background:#111d21;
color:#f1e8cf;font:16px/1.5 system-ui,sans-serif;font-variant-numeric:tabular-nums}
h1,h2,h3{font:normal clamp(38px,6vw,72px)/1.1 Georgia,serif;margin:.15em 0}
h2{font-size:clamp(28px,4vw,38px)}h3{font-size:26px}strong{font-size:.78rem;letter-spacing:.13em;
text-transform:uppercase;color:#e5bf76}p{max-width:82ch;color:#ccd4cd;margin:.6rem 0}
a,summary{color:#f3cd81;cursor:pointer;text-underline-offset:.25em}a:hover,summary:hover{color:white}
nav{display:flex;gap:.6rem 1.5rem;flex-wrap:wrap}section,footer{border-top:1px solid #4f6561;
margin-top:2rem;padding-top:1.4rem}.scroll{overflow-x:auto}table{width:100%;border-collapse:collapse;
font-size:.88rem;margin:.6rem 0}th,td{text-align:right;white-space:nowrap;padding:.42rem .5rem;
border-bottom:1px solid #2a4043}th{font-weight:500}thead th,small{color:#abbbb4}
th:first-child,td:first-child{text-align:left}tbody tr:hover{background:#203539}details{margin-top:.8rem}
article{margin:1.6rem 0;display:grid;grid-template-columns:minmax(16rem,1fr) minmax(25rem,2fr);
gap:1.75rem;border-top:1px solid #334d50;padding-top:1.25rem}article p{font-size:.9rem}
figure{margin:.9rem 0 0}img{display:block;width:100%;height:auto;outline:1px solid #4f6561}
a:hover img{outline:2px solid #f3cd81}.model{text-align:left;white-space:normal}
.note{border-left:2px solid #e5bf76;padding-left:.8rem}.note,td b{color:#f1d299}
@media(max-width:850px){article{display:block}figure{max-width:440px}}
"""


def table(columns, rows):
    head = ''.join(f'<th scope="col">{escape(c)}</th>' for c in columns)
    return (f'<div class="scroll"><table><thead><tr>{head}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


def pack_table(zones, packs):
    rows = []
    for pack in packs:
        row = [f'<tr><th scope="row">{escape(pack_label(pack))}</th>']
        for zone in zones.values():
            counts = zone['packs'].get(pack)
            if counts:
                row.append(f'<td><small>{counts["models"]} · </small>{counts["placed"]:,}</td>')
            else:
                row.append('<td>–</td>')
        rows.append(''.join(row) + '</tr>')
    return table(['Pack', *(z['name'] for z in zones.values())], rows)


def population_line(population):
    if population is None:
        return '<p>No population export was available.</p>'
    groups = []
    for key in ('wildlife', 'enemies'):
        counts = population[key]
        items = ', '.join(f"{name.replace('_', ' ').title()} {n}" for name, n in counts.most_common())
        groups.append(f'<p><strong>{key.title()}</strong> &nbsp; {escape(items or "None")}</p>')
    if population['bosses']:
        groups.append(f'<p><strong>Bosses</strong> &nbsp; {escape(" · ".join(population["bosses"]))}</p>')
    return ''.join(groups)


def card(out, rid, zone):
    name = escape(zone['name'])
    paths = [f'reviews/wild-{rid}-{i}.png' for i in (0, 1)]
    images = [p for p in paths if (out / p).is_file()]
    visual = ''
    if images:
        visual = (f'<figure><a href="{images[0]}"><img loading="lazy" src="{images[0]}" '
                  f'width="1280" height="800" alt="Landscape in {name}"></a></figure>')
        if len(images) > 1:
            visual += f'<p><a href="{images[1]}">Second landscape view</a></p>'
    rows = []
    for role_name in ROLES:
        if role_name not in zone['roles']:
            continue
        role_counts = zone['roles'][role_name]
        model = zone['examples'][role_name]
        tooltip = f'{model["local_share"]:.1%} of this group here, {model["overall_share"]:.1%} across the map'
        rows.append(f'<tr><th scope="row">{role_name}</th><td>{role_counts["models"]}</td>'
                    f'<td>{role_counts["placed"]:,}</td><td class="model" title="{tooltip}">'
                    f'{escape(model["name"])} <small>· {escape(pack_label(model["pack"]))}</small></td>'
                    f'<td>{model["placed"]:,}</td></tr>')
    examples_table = table(['Scenery', 'Models', 'Placed', 'Local example · pack', 'Placed'], rows)
    raw = [f'<tr><th scope="row">{escape(label)}</th><td>{r["models"]}</td><td>{r["placed"]:,}</td></tr>'
           for label, r in sorted(zone['categories'].items())]
    raw_table = table(['Editor category', 'Models', 'Placed'], raw)
    note = f'<p class="note">{escape(zone["note"])}</p>' if zone['note'] else ''
    return f'''<article id="zone-{rid}"><div><strong>{escape(zone['terrain'])} · {zone['area_km2']:.2f} km²</strong>
<h3>{name}</h3><p>{zone['placed']:,} placements from {zone['models']} models in {len(zone['packs'])} packs.</p>
{visual}{note}</div><div>{examples_table}{population_line(zone['population'])}
<details><summary>All {len(raw)} editor categories</summary>{raw_table}</details></div></article>'''


def page(out, report):
    zones = report['regions']
    links = [('biomes.csv', 'Filter by model'), ('placements.csv', 'Source catalogue'),
             ('biomes.json', 'Zone data'), ('reviews/index.html', 'Gallery'), ('map/overview.png', 'World map'),
             ('field-guide.html', 'Field guide'), ('encounter-roster.csv', 'Enemy locations'),
             ('../foes/bodies.jpg', 'Enemies'),
             ('../fauna/bodies.jpg', 'Wildlife')]
    nav = ''.join(f'<a href="{p}">{label}</a>' for p, label in links if (out / p).is_file())
    summary = []
    for rid, zone in zones.items():
        pop = zone['population']
        actors = ([sum(pop['wildlife'].values()), sum(pop['enemies'].values()), len(pop['bosses'])]
                  if pop is not None else ['–'] * 3)
        cells = [escape(zone['terrain'].title()), f'{zone["area_km2"]:.2f}', len(zone['packs']),
                 len(zone['categories']), zone['models'], f'{zone["placed"]:,}', *actors]
        summary.append(f'<tr><th scope="row"><a href="#zone-{rid}">{escape(zone["name"])}</a></th>'
                       + ''.join(f'<td>{v}</td>' for v in cells) + '</tr>')
    overview = table(['Zone', 'Terrain', 'km²', 'Packs', 'Categories', 'Models', 'Scenery',
                      'Wildlife', 'Enemies', 'Bosses'], summary)
    biome = report['nature_biomes']
    others = sorted(set(report['packs']) - set(biome))
    coverage = sum(c['placed'] for c in report['biome_roles'].values())
    canopy = report['roles'].get('Canopy', {}).get('placed', 0)
    biome_canopy = report['biome_roles'].get('Canopy', {}).get('placed', 0)
    deck = ''.join(card(out, rid, zone) for rid, zone in zones.items())
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Covenant · Biome review</title><style>{STYLE}</style></head>
<body id="top"><header><strong>Theia &nbsp; / &nbsp; The Seven Roads</strong><h1>Biome review</h1>
<p>{report['placed']:,} scenery placements across {len(zones)} zones draw on {report['models']} models from
{len(report['packs'])} packs. Each model counts once per zone where it appears.</p><nav>{nav}</nav></header>
<main>{overview}<p><small>Terrain shows the regional surface setting before blending. Wildlife and enemies
are admitted spawn locations. Enemy counts include bosses. Select a zone for its model mix.</small></p>
<section><h2>Nature Biomes packs</h2>
<p>{len(biome)} packs from the Nature Biomes series provide {coverage:,} placements, including
{biome_canopy:,} of {canopy:,} canopy placements. Each cell shows models · placements.</p>
{pack_table(zones, biome)}
<details><summary>Other source packs ({len(others)})</summary>{pack_table(zones, others)}</details></section>
<section><h2>Local scenery</h2>
<p>Examples highlight models used more often here than the overall mix for each scenery group would predict.
Hover over a model to compare its shares. The groups use prefab names. Exact editor categories appear below each table.</p>
{deck}</section></main>
<footer><a href="#top">Back to zone counts</a>
<p><small>Each draft object and each additional layer transform counts at its world position.
A grouped tree model counts as one placement. The CSV separately records {report['unassigned']:,} placements in
unnamed map cells. Collision shapes and lights are excluded.</small></p></footer></body></html>'''


def main():
    from play_covenant import DEFAULT_REALM
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('realm', type=Path, nargs='?', default=DEFAULT_REALM)
    out = parser.parse_args().realm
    report = biome_review(out)
    print(out / 'biomes.html', f'{report["placed"]:,} assigned placements from {report["models"]} models, '
          f'{report["unassigned"]:,} unassigned')


if __name__ == '__main__':
    main()
