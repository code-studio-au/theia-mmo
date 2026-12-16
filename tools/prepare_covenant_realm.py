#!/usr/bin/env python3
"""Build a fresh editor draft and local playable Covenant export without changing previous versions."""
import argparse
import os
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from covenant_ground import BIN, DRAFT, OLD, SITES, Ground, build_ground, editor
from covenant_library import read, write
from covenant_models import inventory_report, library, lookup
from covenant_residents import populate, wayside_contacts
from covenant_branches import connect, grade_yards, plant_around
from covenant_capital import expand_capital
from covenant_estates import estates
from covenant_field import TARGETS, field, select_patrols
from covenant_streets import Streets
from covenant_heartlands import millhaven, stoneford
from covenant_seats import valecrown, orndal
from covenant_glades import greenward, canopy, treaty
from covenant_atlas import atlas
from covenant_waysides import waysides
from covenant_gardens import soften
from covenant_encounters import encounters, gameplay, bundle, review_homes, regional_review
from covenant_library import LOCAL, ROOT


def sword_combo(directory):
    """Replace only Sword Slash. Leave Covenant's other abilities and spell list intact."""
    path = directory / read(directory/'gameplay.manifest.json')['abilities']
    profile = read(path)
    source = read(ROOT/'content/gameplay/development-sidekick-combo-abilities.json')
    sword = 'theia.dev.sword-slash'
    combo, = [ability for ability in source['abilities'] if ability['id'] == sword]
    index, = [i for i, ability in enumerate(profile['abilities']) if ability['id'] == sword]
    if len(combo.get('strike_offsets_ms', [])) != 3:
        raise ValueError('Expected the three-impact Sidekick Sword Slash')
    profile['abilities'][index] = combo
    write(path, profile)


def publish(out, preview=False, destination=None, revision=1):
    destination = destination or out
    source = destination/'realm.zone.json'
    target = 'preview-world' if preview else 'playtest'
    flags = []
    if preview:
        zone = read(source)
        for k in ('markers','spawn_groups','quest_areas'):
            zone[k] = []
        source = out/'preview.zone.json'
        write(source,zone)
    else:
        flags = ['--gameplay-template',out/'gameplay/gameplay.manifest.json',
                 '--population','--population-creature',out/'gameplay/creature.json',
                 '--navigation-baker',BIN/'theia-nav-bake','--creature-asset',OLD/'creature.glb',
                 '--population-spacing','3']
    subprocess.run([BIN/'theia-zone-editor','--headless','--zone',source,
                    '--scenery-library',out/'scenery/catalog.json','--export',destination/target,
                    '--content-id','theia.zone.covenant-roads','--revision',str(revision),*flags],
                   env=dict(os.environ, THEIA_NAV_TILE_CACHE=str(LOCAL/'tile-cache')), check=True)


def prepare_patrols(out):
    """Measure candidate positions after projection before choosing the roster."""
    with TemporaryDirectory(prefix='patrol-survey-', dir=out) as temp:
        pilot = Path(temp)
        shutil.copyfile(out/'realm.zone.json', pilot/'realm.zone.json')
        publish(out, destination=pilot)
        select_patrols(out, pilot/'playtest')


def finish(out):
    from covenant_biome_review import biome_review
    from covenant_field_map import field_map
    publish(out)
    regions = regional_review(out)
    if {int(k): v['enemies'] for k,v in regions.items()} != TARGETS:
        raise ValueError('Final population did not retain the surveyed regional counts')
    report = read(out/'playtest/population-export.json')['population_export']
    if not all(report['field']['enemy_patrol_radii_metres']):
        raise ValueError('An individual enemy lost its patrol on final export')
    field_map(out)
    biome_review(out)


def starts(out, selected=()):
    """Bake real alternate spawn anchors. Only the signed-in test player's start changes."""
    from play_covenant import STARTS
    from prepare_covenant_settlements import surface_sampler

    if not set(selected) <= set(STARTS[1:]):
        raise ValueError('Unknown alternate Covenant starting location')
    source = out/'realm.zone.json'
    baseline = read(source)
    surface = surface_sampler(Path(baseline['imported_terrain']['package']))
    landmarks = {m['name'].lower().replace(' ', '-'): m['xz']
                 for m in read(out/'map/overview.json')['landmarks']}
    # Start on the approach, outside the pickets' aggro radius.
    if 'crowsack-yard' in landmarks:
        landmarks['crowsack-yard'] = [1216, 3423]
    for revision, key in reversed(list(enumerate(STARTS[1:], 2))):
        if selected and key not in selected:
            continue
        if key == 'crowsack-yard' and key not in landmarks:
            continue  # Earlier drafts predate the camps.
        destination = out/'starts'/key
        x, z = landmarks[key]
        position = [x, surface(x, z), z]
        draft = destination/'realm.zone.json'
        if (destination/'playtest/population-export.json').is_file():
            if read(draft) != dict(baseline, spawn=position):
                raise ValueError(f'Stale start at {key}. Choose a fresh realm directory.')
            continue
        destination.mkdir(parents=True, exist_ok=True)
        print('Preparing', key, flush=True)
        editor(source, [dict(op='set_spawn', position=position)], draft, out/'scenery/catalog.json')
        if read(draft) != dict(baseline, spawn=position):
            raise ValueError(f'Unexpected edits at {key}')
        publish(out, destination=destination, revision=revision)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--graded',type=Path,help='Reuse a previous sculpt pass')
    parser.add_argument('--preview',action='store_true',help='Fast scenery review with no population bake')
    parser.add_argument('--no-wilds',action='store_true')
    parser.add_argument('--draft-only',action='store_true')
    parser.add_argument('--starts-only',action='store_true',help='Add other starting locations to a completed realm')
    parser.add_argument('--arrival', action='append', default=[],
                        help='Prepare only this alternate starting location (repeatable)')
    args = parser.parse_args()
    out = args.directory.resolve()
    if args.starts_only or args.arrival:
        starts(out, args.arrival)
        return
    out.mkdir(parents=True)
    if args.graded:
        grade = args.graded.resolve()
        zone,ground = read(grade/'graded.zone.json'),Ground(grade/'terrain')
    else:
        zone,ground = build_ground(out)
    shutil.copytree(DRAFT/'gameplay',out/'gameplay')
    sword_combo(out/'gameplay')
    populate(zone,out/'gameplay',SITES,ground)
    gameplay(out)
    scene = Streets(zone,ground,lookup())
    scene.thoroughfares()
    millhaven(scene)
    stoneford(scene)
    valecrown(scene)
    orndal(scene)
    greenward(scene)
    canopy(scene)
    treaty(scene)
    scene.waysides = waysides(scene)
    encounters(scene,out)
    soften(scene)
    # Preserve the surveyed canopy between sites. Only clear the additional
    # yards, access tracks and outer wards, using their final coordinates.
    baseline = (ground, dict(zone, **{key:list(zone[key]) for key in
                ('markers','spawn_groups','paths')}), list(scene.clearings))
    sites = read(ROOT/'content/zones/covenant/estates.json')
    grade_yards(scene, out, sites)
    ground = scene.ground
    expand_capital(scene)
    estates(scene, sites)
    wayside_contacts(scene, out/'gameplay')
    connect(scene, sites)
    write(out/'waysides.json',scene.waysides)
    write(out/'clearings.json',scene.clearings)
    views = out/'reviews'
    if not args.no_wilds:
        from review_covenant import landscape_views
        scene.views.extend(landscape_views(ground))
    write(views/'views.json',scene.views)
    if not args.no_wilds:
        scene.wild = True
        plant_around(scene, baseline)
    review_homes(scene)
    scene.finish()
    scene.layer['trunks'] = scene.trunks
    report = dict(**scene.audit(), counts=scene.usage, painted=len(scene.strokes),
                  public_roads=len(scene.roads), stems=len(scene.trunks))
    write(out/'survey.json',report)
    if report['roads'] or report['contacts']:
        print(report['roads'][:20],report['contacts'],flush=True)
        if not (args.preview or args.draft_only):
            raise ValueError(f"Blocked routes or contact approaches. See {out/'survey.json'}")
    library(out/'scenery',scene.models,scene.layer)
    bundle(out/'scenery/enemies',zone,LOCAL/'foes')
    inventory_report(out)
    source = out/'placed.zone.json'
    write(source,zone)
    editor(source,scene.strokes,out/'realm.zone.json',out/'scenery/catalog.json')
    if not args.preview:
        atlas(zone,ground,SITES,out,scene)
        if not args.no_wilds:
            field(out)
    if not args.draft_only:
        if args.preview or args.no_wilds:
            publish(out,args.preview)
        else:
            prepare_patrols(out)
            finish(out)


if __name__=='__main__':
    main()
