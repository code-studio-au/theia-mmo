#!/usr/bin/env python3
"""Import the Covenant road scenery using build/blender-tools/bin/python.

Run after covenant_library.py has indexed the original Unity packages.
Only the declared prefabs, dependencies and derived GLBs enter the local cache.
"""
from covenant_landmarks import CACHE, convert, stage
from covenant_library import LOCAL, write
from covenant_models import KEYS


PACKS = {
    'abbey': 'Dark Fantasy',
    'citadel': 'Dark Fortress',
    'croft': 'War',
    'trail': 'Adventure',
    'artisan': 'Samurai Empire',
    'depths': 'Dungeon',
}


def selection(keys):
    requests = {}
    for slug, folder in PACKS.items():
        prefix = slug + '/SM_'
        prefabs = [key.removeprefix(prefix) for key in keys if key.startswith(prefix)]
        if not prefabs or len(set(prefabs)) != len(prefabs):
            raise ValueError(f'Empty or duplicate selection in {folder}')
        requests[folder] = slug, ' '.join(prefabs)
    return requests


def main():
    models = convert(selection(KEYS.values()))
    seen = set()
    for key, item in models.items():
        if item['id'] in seen:
            raise ValueError(f'Duplicate roadside model ID at {key}')
        seen.add(item['id'])
        # The selected War and Dungeon meshes are in centimetres. Bake metres
        # into vertex and accessor bounds before deriving regional colliders.
        stage(key, item, CACHE, {}, {}, centimetres=key.startswith(('croft/', 'depths/')))
    write(LOCAL / 'roadside.json', models)
    print(f'Prepared {len(models)} roadside models from {len(PACKS)} source packages')


if __name__ == '__main__':
    main()
