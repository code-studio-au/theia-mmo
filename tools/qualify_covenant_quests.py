#!/usr/bin/env python3
"""Run full-realm journals against fresh, private PostgreSQL clusters.

Build the server example with the quest-playthrough feature first. Each route
has its own newly created character, database and fresh-process reload check.
Homeland routes shortcut travel. Expeditions walk from a simulated pier arrival.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

from private_postgres import Cluster

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT/'build'
ROUTES = {'main': ['--main'], 'all': [], 'alternate': ['--other']}
EXPEDITIONS = ('orc','halfling','vorrath','vaelari')
ROUTES.update({race:[f'--expedition={race}'] for race in EXPEDITIONS})
HOMELANDS = ('human','dwarf','aelari','korrath')
ROUTES.update({race:[f'--homeland={race}'] for race in HOMELANDS})


def run(binary, package, out, temp, name, mandatory_only=False):
    path = out/name
    path.mkdir()
    with Cluster(temp/name, BUILD/'postgres-sdk', isolate_process=True) as db:
        for stage in ('play', 'reload'):
            if stage == 'reload':
                db.restart()
            env = dict(db.test_environment(), THEIA_QA_PACKAGE=str(package),
                       THEIA_QA_REPORT=str(path), THEIA_QA_ROUTES=str(temp/'routes.bin'))
            log = path/f'{stage}.log'
            with log.open('w') as stream:
                flags = ['--mandatory-only'] if mandatory_only else []
                result = subprocess.run([binary, stage, *ROUTES[name], *flags], cwd=ROOT, timeout=900,
                                        stdout=stream, stderr=subprocess.STDOUT, env=env)
            if result.returncode:
                raise RuntimeError(f'{name} {stage} failed. See {log}')
    rows = json.loads((path/'results.json').read_bytes())
    journal = json.loads((path/'snapshot.json').read_bytes())
    actions = (path/'play.log').read_text().splitlines()
    report = dict(completed=len(rows), xp=journal['xp'], revision=journal['revision'],
                  reloaded=True, retries=sum(line.startswith('Incorrect response') for line in actions),
                  alternatives=[json.loads(line.removeprefix('  dialogue ')) for line in actions
                                if line.startswith('  dialogue ') and '.option-' in line])
    if name in EXPEDITIONS:
        bindings = json.loads((package.parent/'campaign-bindings.json').read_text())
        expected = bindings['expeditions'][name]['order']
        report['lift_crossings'] = sum(line.startswith('Used theia.ashen.lift.') for line in actions)
        if ([row['id'] for row in rows if row['status']=='Completed'] != expected
                or len(expected)!=2 or journal['xp']!=0 or report['lift_crossings']!=4):
            raise RuntimeError(f'Incomplete {name} expedition')
    if name in HOMELANDS:
        bindings = json.loads((package.parent/'campaign-bindings.json').read_text())
        route = bindings['homelands'][name]
        done = [row['id'] for row in rows if row['status']=='Completed']
        shared = route.get('shared', [])
        expected = route['main'] if mandatory_only else route['order']
        if (done != expected + shared or not set(route['main'])<=set(done)
                or 'Verified level 20' not in actions):
            raise RuntimeError(f'Incomplete {name} route')
        report.update(level=20, main=len(route['main']), optional=len(expected)-len(route['main']), shared=len(shared))
    print(name, report, flush=True)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--realm', type=Path, default=BUILD/'covenant-realm/seven-roads-story')
    parser.add_argument('--driver', type=Path, default=ROOT/'target/release/examples/covenant_quests')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--verified-routes', type=Path,
                        help='Reuse the offline server patrol bake for this exact package')
    parser.add_argument('--routes-sha256', help='Required operator pin for --verified-routes')
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument('--route', choices=list(ROUTES))
    choice.add_argument('--expeditions', action='store_true', help='Both Ashen Reach visits for each Dominion race')
    choice.add_argument('--homelands',action='store_true',help='One clean character per Covenant race')
    parser.add_argument('--mandatory-only', action='store_true',
                        help='Skip every optional quest on the selected homeland routes')
    args = parser.parse_args()
    if args.mandatory_only and not (args.homelands or args.route in HOMELANDS):
        parser.error('--mandatory-only requires --homelands or a racial route')
    if bool(args.verified_routes) != bool(args.routes_sha256):
        parser.error('Supply both --verified-routes and --routes-sha256')
    out = args.output.resolve()
    package = args.realm.resolve()/'playtest'
    source = package/'world/gameplay/quest.json'
    fingerprint = hashlib.sha256(source.read_bytes()).hexdigest()
    out.mkdir(parents=True, exist_ok=False)
    checks = {}
    with tempfile.TemporaryDirectory(prefix='theia-quests-') as scratch:
        if args.verified_routes:
            patrols = args.verified_routes.read_bytes()
            if hashlib.sha256(patrols).hexdigest()!=args.routes_sha256:
                raise ValueError('Patrol cache differs from the supplied SHA-256')
            # The authority also checks the embedded population and terrain identities.
            (Path(scratch)/'routes.bin').write_bytes(patrols)
        routes = EXPEDITIONS if args.expeditions else HOMELANDS if args.homelands else ('main','all','alternate')
        for key in ([args.route] if args.route else routes):
            checks[key] = run(args.driver.resolve(), package, out, Path(scratch), key, args.mandatory_only)
            if hashlib.sha256(source.read_bytes()).hexdigest() != fingerprint:
                raise RuntimeError('Package changed during the playthrough')
    if not args.route and not args.homelands and not args.expeditions:
        contacts = json.loads((source.parent/'dialogue.json').read_bytes())['contacts']
        wrong = {a['id'] for c in contacts for n in c['nodes'] for a in n['choices']
                 if '.retry-' in a['id']}
        for route in ('all', 'alternate'):
            log = (out/route/'play.log').read_text().splitlines()
            checked = {line.split()[-2] for line in log if line.startswith('Incorrect response left ')}
            if wrong != checked:
                raise RuntimeError(f'Missing retry coverage in {route}')
        expected = {o['interaction'] for q in json.loads(source.read_bytes())['quests']
                    for stage in q['stages'] if stage['completion']['kind'] == 'at_least'
                    for o in stage['objectives'] if '.option-' in o.get('interaction', '')}
        if set(checks['all']['alternatives'] + checks['alternate']['alternatives']) != expected:
            raise RuntimeError('Missing choice coverage')
    scope = ('Simulated pier arrival followed by server movement and lift interactions'
             if args.expeditions or args.route in EXPEDITIONS else 'Local simulation with development travel')
    result = dict(quest_sha256=fingerprint, routes=checks, scope=scope)
    (out/'report.json').write_text(json.dumps(result, indent=2)+'\n')


if __name__ == '__main__':
    main()
