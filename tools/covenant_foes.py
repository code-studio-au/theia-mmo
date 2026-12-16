#!/usr/bin/env python3
"""Stage and bake Covenant foes from local POLYGON and Polygonal Creatures packages."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import re

from covenant_library import LOCAL, DOWNLOADS, read, write, extract_selected

OUT = LOCAL / 'foes'
FAUNA = LOCAL / 'fauna'
WILDLIFE = ('deer', 'boar', 'goat', 'hen', 'sheep', 'squirrel', 'reindeer')
PACKS = {
    'goblins': 'Biomes/Goblin War Camp Pack/',
    'gait': 'Characters/Animation/Goblin Locomotion Pack/',
    'move': 'Characters/Animation/Base Locomotion Pack/',
    'combat': 'Characters/Animation/Sword Combat Pack/',
    'pirates': 'Characters/Models/Pirates Pack/',
    'rivals': 'Characters/Models/Fantasy Rivals Pack/',
    'fantasy': 'Characters/Models/Fantasy Characters Pack/',
    'lycan': 'Characters/Models/Werewolf Pack/',
    'undead': 'Characters/Models/Zombie Boss Pack/',
    'wild': 'Characters/Models/Creatures Pack v1.0.unitypackage',
    'fauna': 'Characters/Models/Low Poly Animated Animals v3.15.unitypackage',
}
NAMES = ('Idle', 'Walk', 'Run', 'Attack', 'Hit', 'Death')
MOTION = {
    'move': ['A_Idle_Standing_Masc', 'A_Walk_F_Masc', 'A_Run_F_Masc'],
    'gait': ['A_POLY_GBL_Idle_Standing_Neut', 'A_POLY_GBL_Walk_F_Neut', 'A_POLY_GBL_Run_F_Neut'],
    'combat': ['A_Attack_LightCombo01A_Sword', 'A_Hit_F_React_Sword', 'A_Death_F_01_Sword'],
}
# POLYGON characters share the same proportions in the movement source, with
# distinct takes for forward movement and reactions. The lycan uses a stalking gait.
VARIANTS = {
    'move': ['A_Idle_Standing_Femn', 'A_Walk_F_Femn', 'A_Run_F_Femn'],
    'gait': ['A_POLY_GBL_Run_F_Stumble_Neut'],
    'combat': ['A_Idle_Base_Sword', 'A_Idle_Menacing01_Sword', 'A_Idle_EnergeticStance01_Sword',
               'A_Attack_LightCombo01B_Sword', 'A_Attack_LightFencing01_Sword',
               'A_Attack_HeavyCombo01A_Sword', 'A_Attack_HeavyCombo01B_Sword',
               'A_Attack_HeavyStab01_Sword', 'A_Hit_L_React_Sword', 'A_Hit_R_React_Sword',
               'A_Death_B_01_Sword', 'A_Death_L_01_Sword', 'A_Death_R_01_Sword'],
}
# Skin, Unity palette and in-place clip stems. Single-gait animals change cadence when running.
CREATURES = {
    'golem': ('Golem', 'Blue', 'Walk Forward WO Root', 'Run Forward WO Root', 'Double Punch Attack'),
    'treant': ('Treant', 'Green', 'Walk Forward WO Root', None, 'Stomp Attack'),
    'spider': ('Spiderling Venom', 'Green', 'Move Forward Slow WO Root', 'Move Forward Fast WO Root', 'Bite Attack'),
    'dragon': ('Dragon', 'Red', 'Walk Forward WO Root', 'Walk Fast Forward WO Root', 'Bite Attack'),
    'cobra': ('King Cobra', 'Purple', 'Slither Forward WO Root', None, 'Bite Attack'),
    'magma': ('Magma', 'Orange', 'Move Forward WO Root', None, 'Punch Attack'),
    'bat': ('One Eyed Bat', 'Purple', 'Fly Forward', None, 'Melee Attack'),
    'bee': ('Giant Bee', 'Yellow', 'Fly Forward', None, 'Sting Attack'),
}
PEOPLE = {
    'goblin': ('goblins', 'Warrior_Male_01'),
    'goblin_chief': ('goblins', 'King_01'),
    'pirate': ('pirates', 'Pirate_Seaman_01'),
    'pirate_captain': ('pirates', 'Pirate_Captain_01'),
    'skeleton': ('pirates', 'Skeleton_01'),
    'werewolf': ('lycan', 'Werewolf_01'),
    'witch': ('fantasy', 'Female_Witch_01'),
    'dark_elf': ('rivals', 'DarkElf_01'),
    'giant': ('rivals', 'BR_BarbarianGiant_01'),
    'troll': ('rivals', 'BR_Troll_01'),
    'demon': ('rivals', 'BR_RedDemon_01'),
    'zombie': ('undead', 'ZombieBoss_Brute_01'),
}


def creature_names(species):
    skin, color, walk, run, attack = CREATURES[species]
    stem = 'Polygonal ' + skin
    return (stem + '.FBX', stem + ' ' + color,
            [stem + '@' + name + '.FBX' for name in ('Idle', walk, run or walk, attack, 'Take Damage', 'Die')])


def select(pack, inventory):
    if pack == 'fauna':
        return [k for k in inventory if '/Animals/' in k and Path(k).suffix.lower() in ('.mat', '.fbx', '.png')
                and Path(k).name.lower().startswith(WILDLIFE)]
    if pack in MOTION:
        names = {stem + '.fbx' for stem in MOTION[pack] + VARIANTS[pack]}
        return [k for k in inventory if ('/Animations/Polygon/' in k and Path(k).name in names)
                or k.endswith('/PolygonSyntyCharacter.fbx')]
    if pack == 'wild':
        names = set()
        for species in CREATURES:
            model, mat, clips = creature_names(species)
            names.update([model, mat + '.mat', mat + '.png', *clips])
        return [k for k in inventory if Path(k).name in names]
    models = {'Characters', 'CharactersBR', 'Characters_BR', 'SM_Werewolf_01', 'SM_Werewolf_Tail_01',
              'ZombieBoss_Blobbers', 'ZombieBoss_Wretch', 'SM_Wep_Cutlass_01', 'SM_Wep_Cutlass_03',
              'SM_Wep_Club_01', 'SM_Wep_Sword_01', 'SM_Prop_Broom_01', 'SM_Wep_DarkElf_01',
              'SM_Wep_BarbarianGiant_01', 'SM_Wep_RedDemon_01', 'SM_Wep_Troll_01',
              'SM_Chr_Attach_Crown_01', 'SM_Chr_Attach_Crown_02', 'SM_Prop_Wand_01'}
    selected = []
    for path in inventory:
        f = Path(path)
        if 'generic' in path.lower():
            continue
        if f.suffix.lower() in ('.fbx', '.prefab') and (
                f.stem in models or (f.suffix == '.prefab' and f.stem.startswith('SM_Chr_')
                                     and not f.stem.startswith('SM_Chr_Attach'))):
            selected.append(path)
        if f.suffix.lower() in ('.mat', '.png') and re.match(r'(Polygon|FantasyRivals)', f.stem):
            selected.append(path)
    return selected


def stage(pack):
    matches = [r for r in read(LOCAL / 'packages.json') if r['package'].startswith(PACKS[pack])]
    if len(matches) != 1:
        raise ValueError(f"Expected one source for {PACKS[pack]}, found {len(matches)}. Refresh packages.json.")
    record = matches[0]
    digest = record['sha256']
    inventory = read(LOCAL / 'packages' / f'{digest}.json')
    paths = sorted(select(pack, inventory))
    if not paths:
        raise ValueError(f"No suitable FBX or material sources in {record['package']}")
    key = sha256('\n'.join(paths).encode()).hexdigest()
    dest = OUT / 'sources' / f'{pack}-{digest[:12]}-{key[:12]}'
    if not dest.exists():
        extract_selected(DOWNLOADS / record['package'], dest, paths, include_meta=True,
                         verified_index=(digest, inventory))
    report = read(dest / 'extraction.json')
    if report['archive_sha256'] != digest or sorted(report['selected']) != paths:
        raise ValueError(f'{dest}: mismatched staging directory')
    result = {}
    for section, suffix in [('selected', ''), ('metadata', '.meta')]:
        for source in paths:
            path = (dest / (source + suffix)).resolve(strict=True)
            if not path.is_relative_to(dest) or sha256(path.read_bytes()).hexdigest() != report[section][source]['sha256']:
                raise ValueError(f'Changed staged source: {path}')
            if not suffix:
                if path.name in result:
                    raise ValueError(f'Ambiguous staged filename: {path.name}')
                result[path.name] = path
    print(f'{pack}: {len(result)} sources', flush=True)
    return pack, result


def sources():
    with ThreadPoolExecutor(max_workers=4) as pool:
        result = dict(pool.map(stage, PACKS))
    report = {}
    for pack, group in result.items():
        root = next(p for p in next(iter(group.values())).parents if (p / 'extraction.json').is_file())
        info = read(root / 'extraction.json')
        report[pack] = dict(archive=PACKS[pack], sha256=info['archive_sha256'],
                            staged=str(root.relative_to(LOCAL)), files=len(group))
    write(OUT / 'sources.json', report)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--stage-only', action='store_true', help='Check or extract cached package payloads')
    mode.add_argument('--verify-only', action='store_true', help='Read existing GLBs, reports and portraits')
    args = parser.parse_args()
    if not args.verify_only:
        files = sources()
        if args.stage_only:
            return
        from covenant_foes_bake import bake
        from covenant_foes_fauna import fauna
        from covenant_foes_portraits import sheet
        for species in (*PEOPLE, *CREATURES, *WILDLIFE):
            try:
                if species in WILDLIFE:
                    fauna(files['fauna'], species)
                else:
                    bake(files, species)
            except (OSError, ValueError, KeyError, RuntimeError) as exc:
                raise ValueError(f'Could not convert {species}: {exc}') from exc
        for directory in (OUT, FAUNA):
            sheet(directory)
            sheet(directory, 'bodies')
        sheet(OUT, 'attack', 'Attack', .5)
        sheet(FAUNA, 'run', 'Run', .55)
    from covenant_foes_verify import verify_all
    verify_all()


if __name__ == '__main__':
    main()
