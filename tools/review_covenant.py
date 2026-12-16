#!/usr/bin/env python3
"""Render the authored shot list with Bevy and check the actual scene residency at each camera."""
import argparse
from html import escape
import json
import math
import os
from pathlib import Path
import subprocess

from covenant_library import read, write
from play_covenant import DEFAULT_REALM

# Surveyed gaps in the canopy, then a second look at the exposed rock per region.
# Camera XZ, eye height, target XZ, target height above ground, caption.
LANDSCAPES = {
    1: [(1380,3205,1.75,1347,3210,4,'North road coppice'),
        (203,2474,16,157,2429,4,'West fell')],
    2: [(4230,3962,1.75,4234,3929,4,'River terraces'),
        (2782,5572,20,2733,5618,5,'The Glade Road heights')],
    3: [(5827,4687,1.75,5848,4715,4,'Parkland above Royal Avenue'),
        (6128,3922,14,6093,3875,4,'The northern bluffs')],
    4: [(2414,1962,1.75,2431,1952,3,'Upper pine belt'),
        (1813,1574,25,1772,1525,4,'Above the ore exchange')],
    10: [(2146,6451,1.75,2126,6451,6,'The old orchard wood'),
         (562,6788,26,509,6754,5,'Western escarpment')],
    11: [(3476,6224,1.75,3448,6206,5,'Ridgewatch hunting grounds'),
         (3855,7946,28,3805,7900,3,'Slate country')],
    14: [(3349,2987,1.75,3327,2971,3,'The high pass'),
         (3822,2468,12,3869,2421,3,'Northern basalt ridge')],
}


def landscape_views(ground):
    for region, shots in LANDSCAPES.items():
        for i, (x,z,h,u,v,height,_) in enumerate(shots):
            yield dict(name=f'wild-{region}-{i}',eye=[x,ground(x,z)+h,z],
                       target=[u,ground(u,v)+height,v])


def groups(views, batch):
    """Keep each local walk together. Start a new renderer for distant sites."""
    start = 0
    for i in range(1, len(views)):
        if i - start >= batch or math.dist(views[i-1]['eye'], views[i]['eye']) > 640:
            yield start, views[start:i]
            start = i
    if views:
        yield start, views[start:]


def render(realm, executable, batch):
    folder = realm.resolve()/'reviews'
    views = read(folder/'views.json')
    if not 1<=batch<=12:
        raise ValueError('Use 1 to 12 views per renderer process')
    results, devices = [], []
    for i, shots in groups(views, batch):
        selection = folder/f'set-{i:02}.json'
        log = folder/f'set-{i:02}.log'
        write(selection, shots)
        env = dict(os.environ, THEIA_AUTHORED_WORLD=str(realm.resolve()/'playtest/world'),
                   THEIA_AUTHORED_VIEWS=str(selection), RUST_LOG='warn,theia_client::authored_scene=info')
        args = ([str(executable)] if executable else
                ['cargo','test','--locked','--offline','--release','-p','theia-client'])
        args.extend(['authored_scene::review::capture_authored_views','--ignored','--nocapture']
                    if executable else ['authored_scene::review::capture_authored_views','--','--ignored','--nocapture'])
        with log.open('w') as stream:
            result = subprocess.run(args, env=env, stdout=stream, stderr=subprocess.STDOUT)
        lines = log.read_text().splitlines()
        if result.returncode:
            print(*lines[-16:],sep='\n')
            result.check_returncode()
        device, = [json.loads(line.removeprefix('offscreen_adapter ')) for line in lines
                   if line.startswith('offscreen_adapter ')]
        if device not in devices:
            devices.append(device)
        report = [json.loads(line) for line in lines if line.startswith('{"eye":')]
        if [v['view'] for v in report]!=[v['name'] for v in shots]:
            raise RuntimeError(f'Missing views in {log}')
        for row in report:
            if not row['scene']['ready'] or row['scene']['retractions'] or not (folder/(row['view']+'.png')).is_file():
                raise RuntimeError(f'Incomplete view in {log}')
        results.extend(report)
        print(len(results), '/', len(views), device['name'], [v['view'] for v in report], flush=True)
        write(folder/'render.json', dict(adapters=devices, views=results))


STOPS = [
    ('Millhaven', 'The post mare came home alone. Ask Alden about the missing courier before taking the freight road.',
     'millhaven green market village mill granary pond ancient',
     'Arrival|Village green|Brenna’s stall|The farm lanes|Windmill|Granary|Irrigation pond|The old tree'),
    ('Stoneford', 'From the caravan stop, cross the river to the warehouses. The work track behind the market leads to Greyfall.',
     'stoneford crossing river freight quarry customs',
     'West approach|The river crossing|Under the arch|Freight yard|Greyfall Quarry|Market road'),
    ('Valecrown', 'Rain soaked the public index. The marks bakers pressed into their loaves may be the only way to tell their accounts apart.',
     'avenue valecrown archive court capital stores',
     'Royal Avenue|West gate|Public records|Fountain court|The city walls|North Stores'),
    ('Orndal', 'Count the lights at the shift change. Borin has left two hooks empty. The tracks uphill end at a rockfall.',
     'orndal forge district mine tunnel haul',
     'The Copper Road|Forge|Mining district|Old Mine|Timber gallery|Haul yard'),
    ('Greenward', 'Nivelle needs jars on her rounds. Follow the orchard path from Boughstead to the last press.',
     'boughstead healer greenward orchard press',
     'Boughstead|Healer’s awning|The orchard village|Fruit walk|Orchard Press'),
    ('Canopy Marches', 'At Ridgewatch the game hall keeps count of the voices on each returning patrol. At Slate Shelf two signs point the same way.',
     'ridgewatch watch infirmary slate',
     'The game hall|Ridgewatch|Infirmary|Slate Shelf'),
    ('Treaty Marches', 'The gate wardens lend lamps to each travelling party. Look for the drivers and porters sharing supper beyond the eastern boundary.',
     'border treaty stockade parley',
     'Border Pass|The truce market|Stockade|Parley Camp'),
    ('Between settlements', 'A fallen watchtower, fruit for the next village, an inn where the horses can rest. Look to either side of the track.',
     'wayside-ruined wayside-first-king wayside-hunters wayside-inn wayside-bronze wayside-garden',
     'The ruined tower|First king|Hunters’ camp|Coaching inn|Roadside bronze|Fruit carts'),
]


def gallery(realm):
    folder = realm/'reviews'
    report = read(folder/'render.json')
    views = {row['view']: row for row in report['views']}
    if set(views) != {v['name'] for v in read(folder/'views.json')}:
        raise ValueError('Finish rendering the current shot list before building a gallery')
    devices = ', '.join(d['name'] for d in report['adapters'])
    html = ['''<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>The Seven Roads · Covenant</title>
<style>
*{box-sizing:border-box}body{background:#111d21;color:#f1e8cf;margin:0 auto;padding:0 5vw 10vh;max-width:1440px;
font:16px/1.52 system-ui,sans-serif}header{padding:5vh 0 2vh}h1,h2{font:normal clamp(36px,6vw,80px)/1.1 Georgia,serif;
margin:.12em 0}h2{font-size:clamp(28px,4vw,46px)}strong{letter-spacing:.14em;font-size:.78rem;text-transform:uppercase;color:#e5bf76}
p{max-width:67ch;color:#ccd4cd;margin:.8em 0 1.45em}nav{display:flex;gap:10px 24px;flex-wrap:wrap}
a{color:#f3cd81;text-underline-offset:.28em}a:hover,a:focus-visible{color:white}
section{margin:40px 0 64px;padding-top:24px;border-top:1px solid #4f6561}
article{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr));gap:20px}
figure{margin:0}img{display:block;width:100%;height:auto;outline:1px solid #4f6561}
a:hover img,a:focus-visible img{outline:2px solid #f3cd81}figcaption{display:flex;flex-wrap:wrap;
align-items:baseline;gap:.4em;justify-content:space-between;padding:.55em 0}
small{font-variant-numeric:tabular-nums;color:#abbbb4}footer{margin:40px 0}
</style><body id="top"><header><strong>Theia &nbsp; / &nbsp; Covenant</strong><h1>The Seven Roads</h1>
<p>Follow the grain wagons out of Millhaven. At Stoneford, choose a road into the high country, the glades or the capital. Select any view to open the original capture.</p><nav>''']
    html.extend(f'<a href="#stop{i}">{escape(title)}</a>' for i, (title, *_) in enumerate(STOPS, 1))
    connected = [('arrival', 'Entering Millhaven'), ('world-map', 'The regional chart'),
                 ('bounty', 'The Yellow Trail'), ('play-crowsack-yard', 'Crowsack Yard approach'),
                 ('play-watch', 'The same watch after 29 seconds on patrol'),
                 ('play-sword', 'Sword Slash at Crowsack Yard'), ('play-reset', 'Developer position reset'),
                 ('encounter', 'A Sack Snatcher on the grain trail'),
                 ('play-stoneford', 'Stoneford market'), ('play-valecrown', 'Royal Avenue'),
                 ('quest', 'Lysa and the baker’s mark'), ('play-orndal', 'Orndal'),
                 ('play-old-mine', 'Old Mine approach'), ('underground', 'Inside the Old Mine'),
                 ('play-boughstead', 'Boughstead'), ('play-ridgewatch', 'Ridgewatch'),
                 ('play-border-pass', 'Border Pass'), ('deer','Deer at the forest margin')]
    connected = [(key, caption) for key, caption in connected if (folder/f'{key}.png').is_file()]
    if connected:
        html.append('<a href="#player">In play</a>')
    for path, caption in [('../field-guide.html', 'Field guide'), ('editor.png', 'Zone Studio'),
                          ('../map/overview.png', 'World map'),
                          ('../placements.csv', 'Model catalogue'), ('../biomes.html', 'Biome review'),
                          ('../region-review.json', 'Zone counts'),
                          ('../encounter-roster.csv', 'Enemy locations'), ('../../foes/bodies.jpg', 'Enemies'),
                          ('../../fauna/bodies.jpg', 'Wildlife'), ('../../canopies/preview.jpg', 'Tree models')]:
        if (folder/path).is_file():
            html.append(f'<a href="{path}">{caption}</a>')
    html.append('</nav></header><main>')

    def figure(key, caption, position=''):
        if not (folder/f'{key}.png').is_file():
            raise ValueError(f'Missing capture {key}')
        return (f'<figure><a href="{key}.png"><img loading="lazy" width="1280" height="800" '
                f'src="{key}.png" alt="{escape(caption)}"></a><figcaption>{escape(caption)}'
                f'<small>{position}</small></figcaption></figure>')

    camps = read(realm/'encounters.json') if (realm/'encounters.json').is_file() else []
    sites = read(realm/'waysides.json') if (realm/'waysides.json').is_file() else []
    from covenant_capital import VIEWS, WARD_VIEWS
    destinations = {s['view'] for s in sites if s.get('big')}
    destinations.update(row[0] for row in WARD_VIEWS.values())
    destinations.update(f"camp-{c['group']}" for c in camps)
    counts = read(realm/'region-review.json') if (realm/'region-review.json').is_file() else {}
    for i, (title, intro, keys, labels) in enumerate(STOPS, 1):
        region = [*LANDSCAPES, None][i-1]
        for n, shot in enumerate(LANDSCAPES.get(region, [])):
            key = f'wild-{region}-{n}'
            if key in views:
                keys += ' '+key
                labels += '|'+shot[-1]
        if region == 3:
            for caption, (key, *_) in VIEWS.items():
                if key in views:
                    keys += ' '+key
                    labels += '|'+caption
        for site in sites:
            if site.get('big') and site['region'] == region:
                keys += ' '+site['view']
                labels += '|'+site['title']
        for camp in camps:
            if camp['region'] == region:
                keys += f" camp-{camp['group']}"
                labels += f"|{camp['name']} · {camp['boss']}"
        details = ''
        if row := counts.get(str(region)):
            animals = sum(row['wildlife'].values())
            details = (f'<small>{row["enemies"]:,} enemies including {row["bosses"]} leaders'
                       f' &nbsp; · &nbsp; {animals} neutral animals &nbsp; · &nbsp; '
                       f'{row["trees"]:,} tree trunks</small>')
        html.append(f'<section id="stop{i}"><strong>{i:02} &nbsp; / &nbsp; 08</strong>'
                    f'<h2>{escape(title)}</h2>{details}<p>{escape(intro)}</p><article>')
        for key, caption in zip(keys.split(), labels.split('|'), strict=True):
            x, _, z = views.pop(key)['eye']
            position = f'X {x:.0f} &nbsp; Z {z:.0f}'
            if key in destinations and (realm/'field-guide.html').is_file():
                position = f'<a href="../field-guide.html#{escape(key)}">Find on map</a> · '+position
            html.append(figure(key, caption, position))
        html.append('</article></section>')
    if views:
        raise ValueError(f'Uncaptioned shots {sorted(views)}')
    if connected:
        html.append('<section id="player"><strong>Connected client</strong><h2>In play</h2>'
                    '<p>Private Linux playtests with temporary local characters.</p><article>')
        html.extend(figure(key, label) for key, label in connected)
        html.append('</article></section>')
    html.append(f'</main><footer><p>Scenery views rendered in Bevy on {escape(devices)} without '
                'actors or interface. Each coordinate marks the camera position in metres.</p>'
                '<a href="#top">Back to the roads</a></footer></body></html>')
    (folder/'index.html').write_text('\n'.join(html), encoding='utf-8')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--realm',type=Path,default=DEFAULT_REALM)
    parser.add_argument('--binary',type=Path,help='Prepared theia-client test executable')
    parser.add_argument('--batch',type=int,default=5)
    parser.add_argument('--gallery-only',action='store_true',help='Rebuild the local gallery from existing captures')
    args = parser.parse_args()
    if not args.gallery_only:
        render(args.realm,args.binary,args.batch)
    gallery(args.realm)
