#!/usr/bin/env python3
"""Build and open the isolated Sidekick character lab using locally prepared assets."""
import argparse
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, default=ROOT / 'build/sidekick-lab/art')
    parser.add_argument('--save', type=Path, default=ROOT / 'build/sidekick-lab/look.json')
    parser.add_argument('--evidence', type=Path, default=ROOT / 'build/sidekick-lab/native')
    args = parser.parse_args()
    if not (args.assets / 'catalogue.json').is_file():
        parser.error('Prepare the owned packages first; see docs/assets/SIDEKICK_LAB.md')
    environment = os.environ.copy()
    sdk = ROOT / 'build/native-sdk/usr/lib/x86_64-linux-gnu'
    if sdk.is_dir() and os.name == 'posix':
        for key, value in [('PKG_CONFIG_PATH', sdk / 'pkgconfig'), ('LIBRARY_PATH', sdk)]:
            environment[key] = str(value) + (os.pathsep + environment[key] if environment.get(key) else '')
    return subprocess.call(['cargo', 'run', '--release', '-p', 'theia-client', '--example',
                            'sidekick_lab', '--', '--assets', str(args.assets.resolve()),
                            '--save', str(args.save.resolve()), '--evidence', str(args.evidence.resolve())],
                           cwd=ROOT, env=environment)


if __name__ == '__main__':
    raise SystemExit(main())
