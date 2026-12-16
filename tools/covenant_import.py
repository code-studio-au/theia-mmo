#!/usr/bin/env python3
"""Resolve additional props from the original Unity packages into an isolated local cache."""
import json
from pathlib import Path
from subprocess import run

from covenant_library import ROOT, DOWNLOADS, LOCAL, read, write

SELECTION = {
    'Western Frontier': ('frontier', '''Env_Mine_Entrance_01 Env_Mine_Framing_01 Env_Mine_Framing_02
        Env_Mine_Tunnel_01 Env_Mine_Tunnel_Wide_01 Env_Mine_Tunnel_Wide_End_01
        Env_Mine_Tunnel_Rocks_01 Env_Mine_Track_Straight_01 Env_Mine_Tunnel_Blocker_01'''),
    'Meadow Forest': ('meadow', '''Bld_Stone_Cabin_01 Bld_Windmill_01 Bld_Windmill_02
        Env_CropField_Clump_01 Env_CropField_Clump_02 Env_Tree_Birch_01 Env_Tree_Meadow_02
        Prop_ScareCrow_01 Prop_Camp_Tent_01 Prop_HandCart_01'''),
    'Farm': ('farm', '''Bld_Barn_03 Bld_ProduceStand_01 Prop_Chicken_Coop_01
        Prop_Scarecrow_01 Env_Tree_Apricot_Grown_01 Env_Tree_Plum_Grown_01
        Prop_Plant_Wheat_Optimised_04 Prop_Plant_Wheat_Optimised_03 Prop_Cabbage_01_L'''),
    'Pirate Realm': ('pirate', '''Bld_Dock_Preset_01 Bld_Dock_Preset_02 Veh_Rowboat_01
        Prop_Rowboat_Oar_01 Prop_Wreck_Rowboat_01'''),
    'Vikings': ('north', '''Bld_Guard_Tower_01 Bld_BoatHouse_02 Bld_Base_Long_Door_01
        Bld_Roof_Long_01 Bld_Tower_01 Bld_Stall_Cover_01 Veh_FishingBoat_01 Prop_Net_01'''),
    'Goblin War Camp': ('camp', '''Bld_Mine_Tower_01 Bld_Mine_Wheel_01 Bld_Log_Wall_01
        Bld_Gate_01'''),
    'Swamp Marshland': ('fen', '''Env_Reeds_01 Env_Reeds_02 Env_Tree_Swamp_02
        Env_Tree_Mangrove_01 Bld_Shack_Ruins_01 Bld_Shack_Swamp_01'''),
}


def main():
    cache = LOCAL / 'imports'
    packs = {Path(p['package']).parent.name: p for p in read(LOCAL / 'packages.json')}
    extra = {}
    for folder, (alias, names) in SELECTION.items():
        pack = packs[folder + ' Pack']
        sha = pack['sha256']
        source = read(LOCAL / 'packages' / (sha + '.json'))
        ids = {Path(k).stem: v['guid'] for k, v in source.items() if k.endswith('.prefab')}
        requested = {'SM_' + k: ids['SM_' + k] for k in names.split()}
        print(folder, len(requested), flush=True)
        directory = cache / 'converted' / sha
        missing = [g for g in requested.values() if not (directory / g / 'catalog.json').exists()]
        if missing:
            run([ROOT / 'build/blender-tools/bin/python', ROOT / 'tools/browse_synty_packs.py',
                 'convert', DOWNLOADS / pack['package'], cache], check=True, text=True,
                input=json.dumps(dict(archive_hash=sha, pack=pack['package'], ids=missing)))
        for name, guid in requested.items():
            path = directory / guid / 'catalog.json'
            if not path.exists():
                raise FileNotFoundError(f"Missing {name} in {folder} at {path}")
            item, = read(path)['assets']
            extra[alias + '/' + name] = dict(item, root=str(path.parent.relative_to(ROOT)))
        write(LOCAL / 'extra.json', extra)


if __name__ == '__main__':
    main()
