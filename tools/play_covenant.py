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
STARTS = ('millhaven', 'stoneford', 'valecrown', 'orndal', 'boughstead', 'ridgewatch',
          'border-pass', 'old-mine', 'crowsack-yard')


def wayfarer():
    """Use the creator's Human preset. Zero indices keep its approved parts and swatches."""
    catalogue = json.loads((ROOT/'crates/core/src/appearance/sidekick-v1.json').read_text())
    race = next(i for i, row in enumerate(catalogue['races']) if row['id'] == 'human')
    preset = catalogue['races'][race]
    defaults = json.loads((ROOT/'apps/client/src/sidekick_customiser/player-defaults.json').read_text())
    return validate(dict(schema=4, race=race, female=defaults[preset['preset']]['female'],
                         parts=[0] * len(catalogue['parts'][preset['parts']]), colours=[0] * 67))


def inputs(directory, window, start='millhaven'):
    directory = directory.resolve()
    if start not in STARTS:
        raise ValueError('Unknown Covenant start')
    location = directory if start == 'millhaven' else directory/'starts'/start
    return argparse.Namespace(
        package=location/'playtest', map_directory=directory/'map',
        # The base actor library remains required for the shared character scene.
        # The selected account appearance chooses the rendered player and portrait.
        players=BUILD/'modular-hero-v2/art', binaries=ROOT/'target/release',
        appearance=wayfarer(),
        fantasy_ui=BUILD/'sidekick-lab/game-hud', window_size=window,
        ui_preferences=LOCAL/'interface.json', arrival=start.replace('-', ' ').title(), character_name='Wayfarer',
        output=LOCAL/'sessions'/secrets.token_hex(10), zone=location/'realm.zone.json',
        gameplay_template=directory/'gameplay/gameplay.manifest.json',
        creature_definition=directory/'gameplay/creature.json',
        creature_asset=directory/'playtest/creature.glb',
        scenery_library=directory/'scenery/catalog.json',
        access_path=None, session_seconds=43200,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--realm', type=Path, default=DEFAULT_REALM)
    parser.add_argument('--start', type=str.lower, choices=STARTS, default='millhaven',
                        help='Choose the saved start of a fresh session')
    parser.add_argument('--trace', action='store_true', help='Write input and render evidence for local qualification')
    parser.add_argument('--window-size', default='1600x1000')
    parser.add_argument('--fullscreen', action='store_true', help='Start the game in borderless fullscreen')
    parser.add_argument('--editor', action='store_true')
    args = parser.parse_args()
    settings = inputs(args.realm, args.window_size, args.start)
    settings.trace = args.trace
    settings.fullscreen = args.fullscreen
    if not settings.zone.is_file():
        parser.error('Missing draft. Build the realm and its alternative starts with prepare_covenant_realm.py.')
    if args.editor:
        edit(settings)
    else:
        art = BUILD/'sidekick-customiser/art'
        for asset in ('catalogue.json', 'races/human/player-motion.glb'):
            if not (art/asset).is_file():
                parser.error(f'Missing prepared Sidekick player asset {art/asset}')
        play(settings)


if __name__ == '__main__':
    main()
