#!/usr/bin/env python3
"""Enter The Seven Roads on a fresh local account, or open an editable copy with --editor."""
import argparse
import json
from pathlib import Path
import secrets

from character_appearance import validate
from edit_local import run as edit
from play_imported_population import run as play

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / 'build'
LOCAL = BUILD / 'covenant-realm'
DEFAULT_REALM = LOCAL/'seven-roads-r9'
STORY_REALM = LOCAL/'seven-roads-story'
FULL_REALM = LOCAL/'covenant-crowns/covenant_r17'
CAPITAL_RACES = {'kar-durn': 'dwarf', 'drom-kar': 'korrath', 'sylvaren': 'aelari'}
HOMELAND_RACES = {**CAPITAL_RACES, 'ashen-reach':'orc', 'orndal':'dwarf', 'karvek':'dwarf',
                  'first-highlands':'korrath', 'wardstone-uplands':'korrath',
                  'boughstead':'aelari', 'ridgewatch':'aelari'}
STARTS = ('millhaven', 'stoneford', 'valecrown', 'orndal', 'boughstead', 'ridgewatch',
          'border-pass', 'old-mine', 'crowsack-yard')


def wayfarer(race_id='human'):
    """Use the creator's racial preset. Zero indices keep its approved parts and swatches."""
    catalogue = json.loads((ROOT/'crates/core/src/appearance/sidekick-v1.json').read_text())
    race = next(i for i, row in enumerate(catalogue['races']) if row['id'] == race_id)
    preset = catalogue['races'][race]
    defaults = json.loads((ROOT/'apps/client/src/sidekick_customiser/player-defaults.json').read_text())
    return validate(dict(schema=4, race=race, female=defaults[preset['preset']]['female'],
                         parts=[0] * len(catalogue['parts'][preset['parts']]), colours=[0] * 67))


def inputs(directory, window, start='millhaven', race=None):
    directory = directory.resolve()
    if start not in STARTS:
        if not (directory/'districts.json').is_file():
            raise ValueError('Unknown Covenant start')
        from prepare_covenant_continent import arrival_points
        if start not in arrival_points():
            raise ValueError('Unknown Covenant start')
    location = directory if start == 'millhaven' else directory/'starts'/start
    if race is None and (directory/'districts.json').is_file():
        race = HOMELAND_RACES.get(start)
    return argparse.Namespace(
        package=location/'playtest', map_directory=directory/'map',
        # The base actor library remains required for the shared character scene.
        # The selected account appearance chooses the rendered player and portrait.
        players=BUILD/'modular-hero-v2/art', binaries=ROOT/'target/release',
        appearance=wayfarer(race or 'human'),
        fantasy_ui=BUILD/'sidekick-lab/game-hud', window_size=window,
        ui_preferences=LOCAL/'interface.json', arrival=start.replace('-', ' ').title(), character_name='Wayfarer',
        output=LOCAL/'sessions'/secrets.token_hex(10), zone=location/'realm.zone.json',
        gameplay_template=directory/'gameplay/gameplay.manifest.json',
        creature_definition=directory/'gameplay/creature.json',
        creature_asset=directory/'playtest/creature.glb',
        scenery_library=directory/'scenery/catalog.json',
        access_path=None, session_seconds=43200,
    )


def local_realm():
    # Keep release audits pinned to R9. Only switch the interactive shortcut
    # when the derived default playtest has actually finished exporting.
    if (STORY_REALM/'playtest/population-export.json').is_file():
        return STORY_REALM
    return DEFAULT_REALM


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    world = parser.add_mutually_exclusive_group()
    world.add_argument('--realm', type=Path, default=local_realm())
    world.add_argument('--full', action='store_const', const=FULL_REALM, dest='realm',
                       help='Use the full Covenant realm with Ashen Reach.')
    parser.add_argument('--start', type=str.lower, default='millhaven',
                        help='Choose the saved start of a fresh session')
    parser.add_argument('--race', choices=['human', *CAPITAL_RACES.values(), 'orc', 'halfling', 'vaelari', 'vorrath'],
                        help='Override the Sidekick look for this local session')
    parser.add_argument('--trace', action='store_true', help='Write input and render evidence for local qualification')
    parser.add_argument('--window-size', default='1600x1000')
    parser.add_argument('--fullscreen', action='store_true', help='Start the game in borderless fullscreen')
    parser.add_argument('--editor', action='store_true')
    args = parser.parse_args()
    if args.start!='millhaven' and (args.realm/'districts.json').is_file():
        from prepare_covenant_continent import arrival, arrival_points
        if args.start not in arrival_points():
            parser.error('Available alternate starts are '+', '.join(arrival_points()))
        arrival(args.realm.resolve(),args.start)
    elif args.start not in STARTS:
        parser.error('This start requires the full realm. Use --full.')
    settings = inputs(args.realm, args.window_size, args.start, args.race)
    settings.trace = args.trace
    settings.fullscreen = args.fullscreen
    if not settings.zone.is_file():
        parser.error('Missing draft. Prepare the base realm or run covenant_campaign.py with --starts.')
    if args.editor:
        edit(settings)
    else:
        art = BUILD/'sidekick-customiser/art'
        districts = args.realm/'districts.json'
        rigs = ('human', 'dwarf', 'troll', 'elf') if districts.is_file() else ('human',)
        if districts.is_file() and 'AR' in json.loads(districts.read_bytes())['districts']:
            rigs += ('orc', 'halfling')
        for asset in ('catalogue.json', *(f'races/{rig}/player-motion.glb' for rig in rigs)):
            if not (art/asset).is_file():
                parser.error(f'Missing prepared Sidekick player asset {art/asset}')
        play(settings)


if __name__ == '__main__':
    main()
