"""Strict legacy and full cosmetic catalogues shared by account-launcher handoffs."""
FIELDS = ('body', 'face', 'hair', 'facial_hair', 'skin', 'hair_colour', 'outfit')
COUNTS = (2, 4, 5, 4, 4, 4, 2)


def validate_legacy(value):
    if not isinstance(value, dict) or set(value) != {'schema', *FIELDS}:
        raise ValueError('Invalid character appearance')
    if type(value['schema']) is not int or value['schema'] != 1:
        raise ValueError('Unsupported character appearance')
    if any(type(value[k]) is not int or not 0 <= value[k] < n for k, n in zip(FIELDS, COUNTS)):
        raise ValueError('Invalid character appearance choice')
    if value['body'] == 1 and value['facial_hair'] != 0:
        raise ValueError('Unsupported facial hair for this body')
    return dict(value)

# The same checked-in catalogue is embedded by the Rust client/server.
import json
from pathlib import Path
_catalogue_path = Path(__file__).resolve().with_name('modular-catalogue.json')
if not _catalogue_path.is_file():
    _catalogue_path = Path(__file__).resolve().parents[1] / 'content/characters/modular-catalogue.json'
CATALOGUE = json.loads(_catalogue_path.read_text())
CATALOGUE_FIELDS = CATALOGUE['fields']
FULL_COUNTS = tuple(max(map(len, f['parts'])) for f in CATALOGUE_FIELDS)
FIELD_COUNT = len(FULL_COUNTS)
DYE_COUNT = 7


def validate_sidekick(value):
    if set(value) != {'schema', 'race', 'female', 'parts', 'colours'}:
        raise ValueError('Invalid Sidekick character appearance')
    path = Path(__file__).resolve().with_name('sidekick-v1.json')
    if not path.is_file():
        path = Path(__file__).resolve().parents[1] / 'crates/core/src/appearance/sidekick-v1.json'
    catalogue = json.loads(path.read_text())
    race = value['race']
    if type(race) is not int or not 0 <= race < len(catalogue['races']) or type(value['female']) is not bool:
        raise ValueError('Invalid Sidekick race or body')
    limits = catalogue['parts'][catalogue['races'][race]['parts']]
    slots = sorted(limits, key=int)
    parts = value['parts']
    if not isinstance(parts, list) or len(parts) != len(slots) or any(
        type(choice) is not int or not 0 <= choice <= len(limits[slot])
        for choice, slot in zip(parts, slots)
    ):
        raise ValueError('Invalid Sidekick parts')
    colours = value['colours']
    if not isinstance(colours, list) or len(colours) != 67 or any(
        type(byte) is not int or not 0 <= byte <= 255 for byte in colours
    ):
        raise ValueError('Invalid Sidekick colours')
    if any(code > (8 if i < len(catalogue['palette']) else 0)
           for i, code in enumerate(code for byte in colours for code in (byte & 15, byte >> 4))):
        raise ValueError('Invalid Sidekick swatches')
    return dict(value)


def validate(value):
    if isinstance(value, dict) and value.get('schema') == 1:
        return validate_legacy(value)
    if not isinstance(value, dict):
        raise ValueError('Invalid character appearance')
    schema = value.get('schema')
    if type(schema) is int and schema == 4:
        return validate_sidekick(value)
    expected = {'schema', 'parts', *FIELDS} | ({'dyes'} if schema == 3 else set())
    if set(value) != expected:
        raise ValueError('Invalid character appearance')
    if type(value['schema']) is not int or value['schema'] not in (2, 3):
        raise ValueError('Unsupported character appearance')
    parts = value['parts']
    if not isinstance(parts, list) or len(parts) != FIELD_COUNT - 7:
        raise ValueError('Invalid character part choices')
    values = [value[k] for k in FIELDS] + parts
    if any(type(v) is not int or v < 0 or v >= n for v, n in zip(values, FULL_COUNTS)):
        raise ValueError('Invalid character appearance choice')
    if any(v >= len(f['parts'][values[0]]) for v, f in zip(values, CATALOGUE_FIELDS)):
        raise ValueError('Unsupported choice for this body')
    result = dict(value, parts=list(parts))
    if schema == 3:
        dyes=value['dyes']
        if not isinstance(dyes,list) or len(dyes)!=DYE_COUNT:
            raise ValueError('Invalid clothing dye channels')
        for colour in dyes:
            if colour is not None and (not isinstance(colour,list) or len(colour)!=3 or any(type(c) is not int or not 0<=c<=255 for c in colour)):
                raise ValueError('Invalid clothing dye colour')
        result['dyes']=[list(colour) if colour is not None else None for colour in dyes]
    return result


def default_values(body=0):
    return [body, 0, 1, 0, 0, 0, 0, 1] + [0] * (FIELD_COUNT - 8)


def selected_parts(values):
    body, face, hair, beard, skin, colour, outfit = values[:7]
    cover = values[18]
    result = []
    base = ('Torso', 'Hips', 'ArmUpperLeft', 'ArmUpperRight', 'ArmLowerLeft',
            'ArmLowerRight', 'HandLeft', 'HandRight', 'LegLeft', 'LegRight')
    for i, (field, value) in enumerate(zip(CATALOGUE_FIELDS, values)):
        if face >= 23 and i in (2, 3, 7, 18, 20):
            continue
        if i == 2 and cover and not 12 <= cover <= 15:
            continue
        if i == 3 and 12 <= cover <= 15:
            continue
        if 8 <= i < 18 and value == 0:
            result.append(f'Chr_{base[i-8]}_{("Male", "Female")[body]}_{(1,3)[outfit]:02}')
        elif field['parts'][body][value]:
            result.append(field['parts'][body][value])
    return result
