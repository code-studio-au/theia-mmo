"""Check authored residents against the exact Sidekick wardrobe used by players."""
from collections import Counter
import json
import unittest

from character_appearance import validate
from covenant_wardrobe import (
    ARMOUR, ART, BODY, GOLD, LIVERIES, OUTFITS, RACES, ROSTERS, WIRE, WOMEN,
    ROLES, RANKS, UNIFORMS, _swatches, appearance, human_enemy_appearance, resident_appearance,
)


def unpack(packed):
    return {p: packed[i//2] >> (4*(i % 2)) & 15 for i, p in enumerate(WIRE['palette'])}


class CapitalCasting(unittest.TestCase):
    def test_linked_cells_and_nibble_order(self):
        for code in RACES:
            for livery in LIVERIES[code]:
                packed = _swatches(3, 7, 5, livery)
                self.assertEqual(len(packed), 67)
                cells = unpack(packed)
                self.assertEqual({cells[p] for p in (1, 6, 7, 14)}, {3})
                self.assertEqual({cells[p] for p in (30, 31, 32, 35)}, {7})
                self.assertEqual((cells[26], cells[27]), (5, 5))
                self.assertEqual((cells[42], cells[43], cells[160]), livery)
                self.assertTrue(all(0 <= v <= 8 for v in cells.values()))
                self.assertEqual(packed[-1] >> 4, 0)

    def test_no_duplicate_casting(self):
        for code, outfits in ROSTERS.items():
            counts = Counter(p for slugs in outfits.values() for p in slugs.split())
            self.assertTrue(all(count == 1 for count in counts.values()))
            self.assertTrue(WOMEN[code] < counts.keys())


@unittest.skipUnless((ART/'catalogue.json').is_file(), 'requires locally prepared Sidekick art')
class SidekickResidents(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from covenant_player_assets import DEFAULTS, player_catalogue
        cls.parts = player_catalogue(json.loads((ART/'catalogue.json').read_text()),
                                     WIRE, json.loads(DEFAULTS.read_text()))['parts']

    def test_leaders(self):
        for code, slug, female in [('D3', 'bromund', False), ('A3', 'seralyth', True),
                                   ('K3', 'dromak', False)]:
            look = appearance(code, slug, slug, 'noble')
            self.assertEqual(look, appearance(code, f'{code.lower()}-{slug}', 'Ruler', 'noble'))
            self.assertEqual(look['female'], female)
            self.assertEqual(unpack(look['colours'])[160] == GOLD, code != 'K3')

    def test_every_trade_and_race_uses_staged_player_parts(self):
        used = set()
        for race in UNIFORMS:
            for role in sorted(ROLES):
                for n in range(8):
                    female = bool(n % 2)
                    look = resident_appearance(race, f'trade-{n}', 'Example', role, female)
                    self.assertEqual(validate(look), look)
                    self.assertEqual(look['female'], female)
                    species = WIRE['races'][look['race']]
                    self.assertEqual(species['id'], race)
                    options = WIRE['parts'][species['parts']]
                    slots = dict(zip(sorted(map(int, options)), look['parts']))
                    self.assertTrue(all(slots[i] for i in BODY))
                    self.assertEqual(sum(bool(slots[i]) for i in ARMOUR),
                                     len(ARMOUR) if role in RANKS else 0)
                    if female:
                        self.assertEqual(slots[9], 0)
                    cells = unpack(look['colours'])
                    self.assertIn(cells[1], range(1, 9))
                    self.assertEqual({cells[i] for i in (1, 6, 7, 14)}, {cells[1]})
                    for slot, choice in slots.items():
                        if choice:
                            used.add((slot, options[str(slot)][choice-1]))
        for slot, key in used:
            part = self.parts[key]
            self.assertEqual(part['slot'], slot)
            self.assertTrue((ART/part['glb']).is_file(), key)

    def test_identity_and_court_dress(self):
        self.assertEqual(resident_appearance('korrath', 'k1-urodan', 'Urodan', 'noble', False),
                         appearance('K3', 'k3-urodan', 'Urodan', 'korrath'))
        for slug in ('aldren', 'corven'):
            look = resident_appearance('human', slug, 'Ruler', 'leader', False)
            self.assertEqual(look, resident_appearance('human', slug, 'Retitled', 'noble', False))
            self.assertEqual(unpack(look['colours'])[160], GOLD)
        civilians = [resident_appearance('human', f'worker-{i}', '', 'worker', i % 2 == 1)
                     for i in range(120)]
        self.assertEqual(len({json.dumps(look) for look in civilians}), len(civilians))
        for cell in (1, 30):
            self.assertEqual({unpack(look['colours'])[cell] for look in civilians}, set(range(1, 9)))

    def test_hostiles_have_bounded_deterministic_variation(self):
        for role in ('bandit', 'pirate', 'pirate_captain', 'cultist', 'witch', 'dark_elf'):
            looks = [human_enemy_appearance(role, i) for i in range(8)]
            self.assertEqual(looks[:4], looks[4:])
            self.assertEqual(len({json.dumps(look) for look in looks}), 4)
            self.assertEqual({WIRE['races'][look['race']]['id'] for look in looks},
                             {'aelari' if role == 'dark_elf' else 'human'})

    def test_every_resident_uses_available_meshes_and_matching_armour(self):
        for code, race in RACES.items():
            looks = []
            for zone, slug in OUTFITS:
                if zone != code:
                    continue
                look = appearance(zone, f'{zone.lower()}-{slug}', slug, 'worker')
                self.assertEqual(validate(look), look)
                species = WIRE['races'][look['race']]
                self.assertEqual(species['id'], race)
                options = WIRE['parts'][species['parts']]
                slots = dict(zip(sorted(map(int, options)), look['parts']))
                self.assertTrue(all(slots[i] for i in BODY))
                self.assertIn(sum(bool(slots[i]) for i in ARMOUR), (0, 6))
                if look['female']:
                    self.assertEqual(slots[9], 0)
                for slot, choice in slots.items():
                    if choice:
                        key = options[str(slot)][choice-1]
                        part = self.parts[key]
                        self.assertEqual(part['slot'], slot)
                        self.assertTrue((ART/part['glb']).is_file(), key)
                looks.append(look)
            self.assertEqual(len(looks), len({json.dumps(look) for look in looks}))
            self.assertGreaterEqual(len({l['parts'][0] for l in looks}), 6)
            self.assertGreaterEqual(len({unpack(l['colours'])[1] for l in looks}), 5)
            self.assertEqual({l['female'] for l in looks}, {False, True})

    def test_plans_and_wardrobes_have_the_same_roster(self):
        from collections import defaultdict
        from covenant_continent import ORIGIN, SITES
        from covenant_provinces import _District
        from covenant_streets import Streets
        import covenant_drom_kar
        import covenant_kar_durn
        import covenant_sylvaren
        models = defaultdict(lambda: dict(bounds=[[-.2, 0, -.2], [.2, 1, .2]]))
        for code, district in (('K3', covenant_drom_kar), ('D3', covenant_kar_durn),
                               ('A3', covenant_sylvaren)):
            zone = dict(origin=ORIGIN, imported_terrain=dict(identity=[]), paths=[], markers=[])
            plan = _District(Streets(zone, lambda x, z: 36., models), code, SITES[code])
            district.build(plan)
            slugs = {slug for slug, *_ in plan.data['people']}
            self.assertEqual(slugs, {f'{code.lower()}-{slug}' for city, slug in OUTFITS if city == code})


if __name__ == '__main__':
    unittest.main()
