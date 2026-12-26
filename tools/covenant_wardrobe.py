"""Dress Covenant residents, Dominion visitors and human adversaries in Sidekick V1.

The authoring catalogue gives the meshes readable names. Only the checked-in
player wardrobe supplies wire indices. Nothing here adds a new body or mesh.
"""
from functools import cache
from hashlib import sha256
import json
from pathlib import Path

from character_appearance import validate


ROOT = Path(__file__).resolve().parents[1]
ART = ROOT/'build/sidekick-customiser/art'
WIRE = json.loads((ROOT/'crates/core/src/appearance/sidekick-v1.json').read_text())
RACES = {'D3': 'dwarf', 'A3': 'aelari', 'K3': 'korrath'}
BODY = range(10, 22)
ARMOUR = range(29, 35)

# Slugs are stable when a line, title or location changes. These are local
# casting choices, including for roles with no specified presentation.
WOMEN = {
    'D3': frozenset('volda berrit molda hegra brynja kelda sigrun maera hild orna sif aldra gerta vil'.split()),
    'A3': frozenset('seralyth caelith petitions ledger yllareth nelari walk aelwen saela lethiel '
                    'herbs watch sireth ilyen sawyer nimarel faelith orielan ithrel avariel keeper'.split()),
    'K3': frozenset('selka nera vorga sela edda sovra velka varka keldra vessa havra mavra odrava runa'.split()),
}

# Commissioned sets and working clothes. The same torso and limb family
# keeps sleeves, gloves and boot cuffs matched across the animation set.
ROSTERS = {
    'D3': {
        'FANT_KNGT_17': 'bromund',
        'FANT_KNGT_02': 'harek oskar',
        'VIKG_WARR_01': 'rurik vigar gerta',
        'VIKG_WARR_02': 'thorek maera hild',
        'VIKG_WARR_04': 'berrit brynja brin',
        'VIKG_WARR_06': 'tarin sif aldra',
        'FANT_SORC_02': 'volda aldrun',
        'FANT_SORC_03': 'uldin sigrun voln',
        'FANT_VILL_01': 'merrik molda sten gundrik hegra kelda fen orna gunn vil',
    },
    'A3': {
        'FANT_SORC_03': 'seralyth chamberlain',
        'FANT_SORC_06': 'caelith yllareth herbs',
        'FANT_SORC_02': 'petitions ledger watch serinel',
        'ELVN_WARR_01': 'walk saela sireth ithrel',
        'ELVN_WARR_02': 'guard edrin calenor avariel neris',
        'ELVN_WARR_03': 'faerun lethiel rennel orielan',
        'FANT_VILL_01': 'aelwen nelari ilyen sawyer nimarel faelith apples keeper',
    },
    'K3': {
        'FANT_SORC_02': 'dromak urodan',
        'FANT_SORC_06': 'hadrak selka nera kavren arev velin',
        'GOBL_FIGT_01': 'ranek oldren',
        'GOBL_FIGT_02': 'ordan varka',
        'GOBL_FIGT_06': 'krodan velka keldra',
        'GOBL_FIGT_08': 'rusk tarek',
        'VIKG_WARR_01': 'vorga morden tovrek korin branik',
        'FANT_VILL_01': 'sela edda sovra marl vessa havra mavra durnak odrava runa',
    },
}
OUTFITS = {(zone, slug): outfit for zone, rows in ROSTERS.items()
           for outfit, slugs in rows.items() for slug in slugs.split()}
ARMOURED = frozenset('bromund harek oskar tarin sif aldra gerta guard edrin calenor avariel '
                      'neris ranek oldren ordan varka rusk tarek'.split())
HAIR = {
    'D3': ('VIKG_WARR_01', 'VIKG_WARR_02', 'VIKG_WARR_04', 'VIKG_WARR_05',
           'FANT_VILL_03', 'FANT_VILL_04', 'FANT_KNGT_02', 'HUMN_BASE_06'),
    'A3': ('ELVN_WARR_01', 'ELVN_WARR_02', 'ELVN_WARR_03', 'ELVN_WARR_04',
           'ELVN_WARR_05', 'ELVN_WARR_06', 'FANT_SORC_04', 'FANT_SORC_06'),
    'K3': ('GOBL_BASE_01', 'GOBL_BASE_03', 'GOBL_BASE_07', 'GOBL_BASE_10',
           'GOBL_FIGT_02', 'GOBL_FIGT_04', 'GOBL_FIGT_07', 'GOBL_FIGT_08'),
}
BEARDS = {
    'D3': ('VIKG_WARR_01', 'VIKG_WARR_02', 'VIKG_WARR_04', 'VIKG_WARR_05',
           'VIKG_WARR_06', 'VIKG_WARR_07', 'VIKG_WARR_08', 'VIKG_WARR_09'),
    'A3': ('HUMN_BASE_04', 'FANT_KNGT_03', 'FANT_VILL_02'),
    'K3': ('GOBL_BASE_01', 'GOBL_BASE_03', 'GOBL_BASE_06', 'GOBL_FIGT_02',
           'GOBL_FIGT_03', 'GOBL_FIGT_04', 'GOBL_FIGT_05', 'GOBL_FIGT_08'),
}

# One-based swatch codes in apps/client/src/sidekick_customiser.rs. The same
# skin index gives warm dwarven, Aelari or slate Korrath complexions according
# to the selected race. Cloth and metal have separate eight-swatch ranges.
LINEN, OCHRE, LEATHER, WINE, MOSS, BLUE, VIOLET, CHARCOAL = range(1, 9)
SILVER, PEWTER, STEEL, IRON, GUNMETAL, GOLD, BRASS, COPPER = range(1, 9)
LIVERIES = {
    'D3': ((WINE, OCHRE, BRASS), (BLUE, LINEN, STEEL), (LEATHER, WINE, COPPER),
           (CHARCOAL, OCHRE, BRASS), (MOSS, LEATHER, PEWTER)),
    'A3': ((MOSS, LINEN, GOLD), (BLUE, MOSS, SILVER), (VIOLET, LINEN, GOLD),
           (LINEN, MOSS, SILVER), (MOSS, OCHRE, BRASS)),
    'K3': ((CHARCOAL, WINE, IRON), (BLUE, OCHRE, PEWTER), (LEATHER, LINEN, COPPER),
           (WINE, LEATHER, GUNMETAL), (VIOLET, CHARCOAL, BRASS)),
}
# Hair, facial hair, skin, hair colour and ceremonial fabric / trim / metal.
LEADERS = {
    'bromund': ('VIKG_WARR_02', 'VIKG_WARR_08', 5, 7, (WINE, CHARCOAL, GOLD)),
    'seralyth': ('ELVN_WARR_03', None, 3, 8, (MOSS, LINEN, GOLD)),
    'dromak': ('GOBL_BASE_07', 'GOBL_FIGT_06', 6, 8, (BLUE, VIOLET, BRASS)),
}


@cache
def _wardrobes():
    """Resolve authoring names against each race's actual part list once."""
    source = json.loads((ART/'catalogue.json').read_text())
    presets = {p['id']: p['pack'] for p in source['presets']}
    wardrobes = {}
    for race, row in enumerate(WIRE['races']):
        table = WIRE['parts'][row['parts']]
        choices = {}
        for slot, ids in table.items():
            for index, key in enumerate(ids, 1):
                part = source['parts'][key]
                if part['slot'] != int(slot) or presets[row['preset']] not in part['packs']:
                    raise ValueError(f'Wardrobe pack or slot mismatch for {key}')
                family = '_'.join(part['name'].split('_')[1:4])
                choices[int(slot), family] = index
        wardrobes[row['id']] = race, sorted(map(int, table)), choices
    return wardrobes


def _swatches(skin, hair, eye, livery):
    cloth, trim, metal = livery
    cells = {key: skin for key in (1, 6, 7, 9, 10, 11, 12, 13, 14)}
    cells.update({key: hair for key in (30, 31, 32, 35)})
    cells.update({33: min(8, hair+1), 36: min(8, hair+1), 26: eye, 27: eye,
                  160: metal, 161: STEEL, 162: IRON,
                  163: metal, 164: metal, 165: SILVER, 166: trim, 167: cloth,
                  186: LEATHER, 187: CHARCOAL, 188: trim, 189: LINEN})
    # Pair both sides of arms, gloves, legs, boots, shoulders, elbows and knees.
    for start in (42, 47, 52, 57, 62, 67, 72, 77, 82, 87, 110, 115, 120, 125, 130, 135):
        base = LEATHER if start in (57, 62, 82, 87) else CHARCOAL if start in (72, 77) else cloth
        for offset, value in enumerate((base, trim, LEATHER, LINEN, CHARCOAL)):
            cells[start+offset] = value
    # The hair accessory cells follow the right foot.
    cells[92] = cells[93] = trim
    packed = [0] * 67
    for i, prop in enumerate(WIRE['palette']):
        packed[i//2] |= cells.get(prop, 0) << (4 * (i % 2))
    return packed


def expedition_appearance(race_id, outfit, hair, female, armoured=False):
    """Use the expedition's livery over each Dominion preset's own face and skin."""
    race, slots, choices = _wardrobes()[race_id]
    body = {slot: outfit for slot in BODY}
    if armoured:
        body.update({slot: outfit for slot in ARMOUR})
    body[2] = hair
    parts = [choices[slot, body[slot]] if slot in body else 0 for slot in slots]
    livery = (WINE, CHARCOAL, BRASS) if armoured else (LEATHER, WINE, COPPER)
    colours = _swatches(0, 0, 0, livery)
    # The ordinary resident palette lightens two hair highlights. Keep the
    # entire preset palette for faces and hair on the visiting races.
    for i, prop in enumerate(WIRE['palette']):
        if prop < 42:
            colours[i//2] &= ~(15 << (4 * (i % 2)))
    return validate(dict(schema=4, race=race, female=female, parts=parts, colours=colours))


def appearance(code, slug, name, role):
    """A schema-4 look, stable under changes to map order and display titles."""
    actor = slug.removeprefix(code.lower()+'-')
    race, slots, choices = _wardrobes()[RACES[code]]
    seed = sha256(f'{code}/{actor}'.encode()).digest()
    female = actor in WOMEN[code] or role == 'woman'
    outfit = OUTFITS.get((code, actor), 'FANT_VILL_01')
    hair = HAIR[code][seed[0] % len(HAIR[code])]
    beard = None
    if not female and (code != 'A3' or actor in ('chamberlain', 'faerun', 'serinel')):
        beard = BEARDS[code][seed[1] % len(BEARDS[code])]
    skin, hair_colour, eye = (1+seed[n] % 8 for n in (2, 3, 4))
    livery = LIVERIES[code][seed[5] % len(LIVERIES[code])]
    if actor in LEADERS:
        hair, beard, skin, hair_colour, livery = LEADERS[actor]
    selected = {slot: outfit for slot in BODY}
    if actor in ARMOURED:
        selected.update({slot: outfit for slot in ARMOUR})
    elif outfit == 'FANT_VILL_01':
        # Keep a complete village work suit under each trade's tunic.
        selected[10] = f'FANT_VILL_{1+seed[6] % 7:02}'
    face = {'D3': 'HUMN_BASE', 'A3': 'ELVN_BASE', 'K3': 'GOBL_BASE'}[code]
    brow = 'GOBL_BASE' if code == 'K3' else 'HUMN_BASE'
    selected[2] = hair
    selected[3] = selected[4] = f'{brow}_{1+seed[7] % 10:02}'
    selected[7] = selected[8] = f'{face}_{1+seed[8] % (9 if code == "A3" else 10):02}'
    selected[35] = f'{face}_{1+seed[9] % (7 if code == "A3" else 10):02}'
    if beard:
        selected[9] = beard
    try:
        parts = [choices[slot, selected[slot]] if slot in selected else 0 for slot in slots]
    except KeyError as error:
        raise ValueError(f'Unavailable Sidekick part for {name} ({slug}): {error}') from error
    return validate(dict(schema=4, race=race, female=female, parts=parts,
                         colours=_swatches(skin, hair_colour, eye, livery)))


# Outside the three hand-cast cities, trade determines construction and dye.
# Armour panels must exist as a complete set for the chosen military outfit.
UNIFORMS = {
    'human': ('FANT_KNGT_01', 'FANT_KNGT_02', 'FANT_KNGT_03'),
    'dwarf': ('VIKG_WARR_04', 'VIKG_WARR_05', 'VIKG_WARR_06'),
    'aelari': ('ELVN_WARR_01', 'ELVN_WARR_01', 'ELVN_WARR_02'),
    'korrath': ('GOBL_FIGT_02', 'GOBL_FIGT_06', 'GOBL_FIGT_08'),
}
RANKS = {'soldier': 0, 'guard': 1, 'captain': 2, 'kingsguard': 2}
TRADE = {
    'leader': ('FANT_SORC_03', 'FANT_SORC_06'),
    'noble': ('FANT_SORC_02', 'FANT_SORC_03', 'FANT_SORC_05'),
    'delegate': ('FANT_SORC_03', 'FANT_SORC_06', 'PIRT_CAPT_04'),
    'ranger': ('ELVN_WARR_01', 'ELVN_WARR_03'),
    'hunter': ('VIKG_WARR_02', 'ELVN_WARR_03', 'VIKG_WARR_04'),
    'farmer': ('FANT_VILL_01',),
    'merchant': ('FANT_VILL_01', 'PIRT_CAPT_03', 'FANT_SORC_01'),
    'worker': ('FANT_VILL_01',),
    'smith': ('VIKG_WARR_01', 'VIKG_WARR_03', 'FANT_VILL_01'),
    'scribe': ('FANT_SORC_01', 'FANT_SORC_02', 'FANT_SORC_04'),
    'healer': ('FANT_SORC_04', 'FANT_SORC_06'),
    'cook': ('FANT_VILL_01',),
    'sailor': ('PIRT_CAPT_01', 'PIRT_CAPT_02', 'FANT_VILL_01'),
    'pirate': ('PIRT_CAPT_02', 'PIRT_CAPT_03', 'PIRT_CAPT_04', 'PIRT_CAPT_05'),
    'pirate_captain': ('PIRT_CAPT_05', 'PIRT_CAPT_04'),
    'witch': ('FANT_SORC_04', 'FANT_SORC_05', 'FANT_SORC_06'),
    'dark_elf': ('ELVN_WARR_01', 'ELVN_WARR_02', 'ELVN_WARR_03'),
    'bandit': ('VIKG_WARR_01', 'VIKG_WARR_02', 'VIKG_WARR_05', 'VIKG_WARR_06'),
    'cultist': ('FANT_SORC_01', 'FANT_SORC_03', 'FANT_SORC_05', 'FANT_SORC_06'),
}
ROLES = frozenset(RANKS) | TRADE.keys()
HUMAN_HAIR = {
    False: ('FANT_KNGT_01', 'FANT_KNGT_02', 'FANT_KNGT_03', 'HUMN_BASE_02',
            'HUMN_BASE_03', 'HUMN_BASE_06', 'HUMN_BASE_08', 'HUMN_BASE_10',
            'FANT_VILL_03', 'PIRT_CAPT_02', 'PIRT_CAPT_04', 'PIRT_CAPT_10'),
    True: ('HUMN_BASE_04', 'HUMN_BASE_05', 'HUMN_BASE_07', 'HUMN_BASE_09',
           'FANT_VILL_02', 'FANT_VILL_05', 'FANT_VILL_06', 'FANT_SORC_02',
           'FANT_SORC_03', 'FANT_SORC_05', 'FANT_SORC_06', 'PIRT_CAPT_09'),
}
HUMAN_BEARDS = ('HUMN_BASE_01', 'HUMN_BASE_04', 'HUMN_BASE_06', 'HUMN_BASE_09',
                'FANT_VILL_01', 'FANT_VILL_03', 'FANT_KNGT_01', 'FANT_KNGT_02',
                'PIRT_CAPT_02', 'PIRT_CAPT_06', 'PIRT_CAPT_09', 'FANT_SORC_03')
HUMAN_CLOTH = ((LINEN, LEATHER, BRASS), (MOSS, LINEN, PEWTER), (LEATHER, OCHRE, IRON),
               (WINE, LEATHER, COPPER), (OCHRE, CHARCOAL, BRASS), (BLUE, LINEN, STEEL))
TRADE_DYES = {
    'captain': (BLUE, OCHRE, GOLD), 'kingsguard': (WINE, LINEN, GOLD),
    'leader': (WINE, OCHRE, GOLD), 'healer': (LINEN, MOSS, SILVER),
    'ranger': (MOSS, CHARCOAL, PEWTER), 'hunter': (LEATHER, MOSS, IRON),
    'cook': (LINEN, BLUE, BRASS), 'smith': (CHARCOAL, LEATHER, COPPER),
    'sailor': (BLUE, LINEN, PEWTER), 'pirate': (WINE, CHARCOAL, BRASS),
    'bandit': (LEATHER, CHARCOAL, GUNMETAL), 'cultist': (CHARCOAL, VIOLET, IRON),
    'pirate_captain': (CHARCOAL, WINE, GOLD), 'witch': (VIOLET, CHARCOAL, COPPER),
    'dark_elf': (CHARCOAL, VIOLET, SILVER),
}
# Hair and beard cuts, complexion and hair swatch go with a commissioned suit.
COURT = {
    'aldren': ('FANT_KNGT_17', 'FANT_KNGT_01', 'FANT_KNGT_03', 3, 7, (WINE, LINEN, GOLD)),
    'corven': ('FANT_SORC_03', 'FANT_SORC_04', 'HUMN_BASE_04', 4, 3, (BLUE, LINEN, GOLD)),
    'garrick': ('FANT_KNGT_03', 'FANT_KNGT_02', 'FANT_KNGT_02', 5, 7, (BLUE, OCHRE, STEEL)),
    'cassian': ('FANT_SORC_02', 'HUMN_BASE_06', 'FANT_VILL_02', 2, 2, (VIOLET, LINEN, BRASS)),
    'mara': ('ELVN_WARR_03', 'FANT_VILL_05', None, 4, 2, (LEATHER, WINE, PEWTER)),
}


def resident_appearance(race_id, slug, name, role, female):
    """Stable schema-4 costume, independent of spawn order and display text."""
    if race_id == 'korrath' and slug == 'k1-urodan':
        return appearance('K3', 'k3-urodan', name, role)
    race, slots, choices = _wardrobes()[race_id]
    code = next((k for k, v in RACES.items() if v == race_id), None)
    seed = sha256(f'{race_id}/{slug}'.encode()).digest()
    haircuts = HAIR[code] if code else HUMAN_HAIR[female]
    beards = BEARDS[code] if code else HUMAN_BEARDS
    dyes = LIVERIES[code] if code else HUMAN_CLOTH
    hair = haircuts[seed[0] % len(haircuts)]
    beard = None
    if not female and seed[13] % 5 < {'human': 3, 'aelari': 1}.get(race_id, 5):
        beard = beards[seed[1] % len(beards)]
    skin, hair_colour, eye = (1+seed[n] % 8 for n in (2, 3, 4))
    livery = dyes[seed[5] % len(dyes)]
    plate = role in RANKS
    if plate:
        outfit = UNIFORMS[race_id][RANKS[role]]
        # Keep the watch in uniform, with ivory and navy reversed in port.
        livery = dyes[0] if code else ((LINEN, BLUE, STEEL) if slug.startswith('s1-')
                                      else (BLUE, LINEN, STEEL))
    else:
        outfits = TRADE[role]
        outfit = outfits[seed[6] % len(outfits)]
        if role in ('delegate', 'noble', 'merchant'):
            livery = (livery[0], LINEN, GOLD if role != 'merchant' else BRASS)
    if role in TRADE_DYES and (not code or not plate):
        livery = TRADE_DYES[role]
    actor = slug.removeprefix('h3-').removeprefix('s1-')
    if not code and actor in COURT:
        outfit, hair, beard, skin, hair_colour, livery = COURT[actor]
        plate = outfit.startswith('FANT_KNGT_')
    selected = {slot: outfit for slot in BODY}
    if plate:
        selected.update({slot: outfit for slot in ARMOUR})
    elif outfit == 'FANT_VILL_01':
        # Cut each pair from one pattern. Gloves have a single complete set.
        for n, (pair, count) in enumerate((((10,), 7), ((11, 12, 13, 14), 3),
                                            ((17,), 6), ((18, 19), 3), ((20, 21), 2))):
            for slot in pair:
                selected[slot] = f'FANT_VILL_{1+seed[14+n] % count:02}'
    face = {'A3': 'ELVN_BASE', 'K3': 'GOBL_BASE'}.get(code, 'HUMN_BASE')
    brow = 'GOBL_BASE' if code == 'K3' else 'HUMN_BASE'
    selected[2] = hair
    selected[3] = selected[4] = f'{brow}_{1+seed[7] % 10:02}'
    selected[7] = selected[8] = f'{face}_{1+seed[8] % (9 if code == "A3" else 10):02}'
    selected[35] = f'{face}_{1+seed[9] % (7 if code == "A3" else 10):02}'
    if beard and not female:
        selected[9] = beard
    try:
        parts = [choices[slot, selected[slot]] if slot in selected else 0 for slot in slots]
    except KeyError as error:
        raise ValueError(f'Unavailable Sidekick part for {name} ({slug}): {error}') from error
    return validate(dict(schema=4, race=race, female=female, parts=parts,
                         colours=_swatches(skin, hair_colour, eye, livery)))


def human_enemy_appearance(role, variant):
    """Four reusable combatants per role, keeping the renderer cache bounded."""
    variant %= 4
    race = 'aelari' if role == 'dark_elf' else 'human'
    return resident_appearance(race, f'hostile-{role}-{variant}', role, role,
                               role == 'witch' or variant == 1)
