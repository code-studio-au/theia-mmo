"""The Seven Roads site survey, editor output and playable package contracts."""
from collections import Counter
from hashlib import sha256
import math
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from covenant_atlas import WARDS
from covenant_encounters import admitted_field
from covenant_field import clear_of_trunks, dispersed, sample, thin
from covenant_library import LOCAL, ROOT, read, write
from covenant_streets import Streets, samples, shift
from play_covenant import DEFAULT_REALM, STARTS, inputs
from prepare_covenant_realm import sword_combo
from review_covenant import groups


class SiteSurvey(unittest.TestCase):
    def test_sword_profile_changes_only_slash_and_survives_rebuild(self):
        slash = 'theia.dev.sword-slash'
        bolt = dict(id='theia.dev.arcane-bolt', cast_ms=1600)
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            write(directory/'gameplay.manifest.json', dict(abilities='skills.json'))
            write(directory/'skills.json', dict(abilities=[bolt, dict(id=slash)]))
            sword_combo(directory)
            first = read(directory/'skills.json')
            sword_combo(directory)
            self.assertEqual(first, read(directory/'skills.json'))
            other, combo = first['abilities']
            self.assertEqual(other, bolt)
            self.assertEqual(combo['id'], slash)
            self.assertEqual(combo['strike_offsets_ms'], [430, 1080, 1960])
            self.assertEqual(combo['requires_main_hand'], 'theia.dev.training-sword')

    def test_field_sampling_respects_exclusions_and_physical_spacing(self):
        area = np.ones((60, 70), dtype=bool)
        area[:, 29:40] = False
        def draw():
            return sample(area.copy(), 12.2, np.random.default_rng(846))
        selected = draw()
        self.assertEqual(selected, draw())
        self.assertGreater(len(selected), 20)
        for i, point in enumerate(selected):
            self.assertTrue(area.flat[point])
            for other in selected[:i]:
                self.assertGreaterEqual(2*math.dist(divmod(point, 70), divmod(other, 70)), 12.2)

    def test_scout_spacing_preserves_road_gaps_and_quiet_countryside(self):
        clear = np.ones((180, 170), dtype=bool)
        clear[:, 82:91] = False
        region = np.full(clear.shape, 1, dtype=np.uint8)
        edge = np.full(clear.shape, 65.)
        points = dispersed(clear, region, edge)
        self.assertEqual(points, dispersed(clear, region, edge))
        self.assertGreater(len(points), 100)
        for x, z in points:
            # At an exact metre boundary either adjacent 2 m sample can
            # contain the site before it is rounded to centimetres.
            self.assertTrue(any(clear[j, i]
                                for i in range(math.ceil((x-1)/2), math.floor((x+1)/2)+1)
                                for j in range(math.ceil((z-1)/2), math.floor((z+1)/2)+1)))
        # Remove a member of the closest pair on each side of a zone
        # boundary, retaining each isolated home.
        points = [(5,0), (23,0), (58,0), (112,0), (158,0), (175,0)]
        dropped = thin(points, [1,1,1,2,2,2], {1:2,2:2})
        self.assertEqual(len(dropped & {0,1}), 1)
        self.assertEqual(len(dropped & {4,5}), 1)
        with self.assertRaisesRegex(ValueError, 'Insufficient'):
            thin(points, [1,1,1,2,2,2], {1:4,2:2})
        with self.assertRaisesRegex(ValueError, 'Crowded'):
            thin([(0, 5), (1, 6)], [1,1], {1:2})

    def test_projected_trunk_clearance_across_neighbouring_cells(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root/'scenery/catalog.json', dict(regional_layer=dict(file='layer.json')))
            write(root/'scenery/layer.json', dict(origin=[40, 0, 80], trunks=[[7.9, 2, 4, .6, 5]]))
            clear = clear_of_trunks(root)
            self.assertFalse(clear([48.89, 2, 84]))
            self.assertTrue(clear([49, 2, 84]))
            self.assertTrue(clear([48, 8, 84]))

    def test_review_batches_do_not_jump_between_distant_sites(self):
        shots = [dict(eye=[x, 44., 3632.]) for x in [1301., 1316., 1347., 3452., 3501.]]
        self.assertEqual(list(groups(shots, 2)), [(0, shots[:2]), (2, shots[2:3]), (3, shots[3:])])

    def test_saved_starts_share_the_chart_and_use_distinct_private_runs(self):
        root = LOCAL/'fixture'
        village = inputs(root, '1280x800')
        mine = inputs(root, '1280x800', 'old-mine')
        self.assertEqual(village.map_directory, mine.map_directory)
        self.assertEqual(village.scenery_library, mine.scenery_library)
        catalogue = read(ROOT/'crates/core/src/appearance/sidekick-v1.json')
        self.assertEqual(village.appearance['schema'], 4)
        self.assertEqual(catalogue['races'][village.appearance['race']]['id'], 'human')
        self.assertEqual(village.appearance, mine.appearance)
        self.assertEqual(village.package, root/'playtest')
        self.assertEqual(mine.package, root/'starts/old-mine/playtest')
        self.assertNotEqual(mine.output, village.output)
        with self.assertRaises(ValueError):
            inputs(root, '1280x800', '../other')

    def test_street_furniture_and_clearances_share_the_bevy_rotation(self):
        x, z = shift(12., 20., 90., 2., -4.)
        self.assertAlmostEqual(x, 8.)
        self.assertAlmostEqual(z, 18.)
        zone = dict(origin=[8, 0, 16], imported_terrain=dict(identity=[1] * 32),
                    paths=[dict(kind='road', points=[[7, 0, 0], [7, 0, 30]])],
                    markers=[dict(position=[8, 0, 23])])
        site = Streets(zone, lambda x, z: 0, {})
        site.box('house', x, z, 90, 10, 7, 2)
        site.box('arch', x, z, 90, 10, 3, 2, base=5.)
        site.box('across the street', 15, 18, 90, 10, 7, 2)
        report = site.audit()
        self.assertEqual([hit[0] for hit in report['roads']], ['house'])
        self.assertEqual([hit[0] for hit in report['contacts']], ['house'])
        self.assertEqual(site.layer['objects'][0]['center'][::2], [0., 2.])

    def test_duplicate_vertices_leave_no_holes_or_double_stamps_at_a_fork(self):
        line = [(0, 0), (4, 0), (4, 0), (4, 2)]
        self.assertEqual(list(samples(line, 2)), [(0, 0), (2, 0), (4, 0), (4, 2)])


PACKAGE = Path(os.environ.get('THEIA_COVENANT_PACKAGE', DEFAULT_REALM/'playtest'))


@unittest.skipUnless('THEIA_COVENANT_PACKAGE' in os.environ or (PACKAGE/'population-export.json').is_file(),
                     'requires the local Covenant art and editor export')
class PlayableExport(unittest.TestCase):
    @unittest.skipUnless((PACKAGE.parent/'starts').is_dir(), 'optional saved starts are absent')
    def test_each_arrival_is_the_same_playable_world_with_a_different_spawn(self):
        root = PACKAGE.parent
        baseline = read(PACKAGE/'zone.json')
        rendering = read(PACKAGE/'world/world.manifest.json')['visual_sha256']
        places = {p['name'].lower().replace(' ', '-'): p['xz']
                  for p in read(root/'map/overview.json')['landmarks']}
        tiles = read(PACKAGE/'navigation/navigation.manifest.json')['tiles']
        field = PACKAGE/'field-enemies.json'
        digest = sha256(field.read_bytes()).digest() if field.exists() else None
        # The builder accepts a subset of alternate arrivals. A selected
        # start retains its stable revision even when earlier ones are absent.
        exported = {p.parent.parent.name for p in (root/'starts').glob('*/playtest/population-export.json')}
        self.assertTrue(exported <= set(STARTS[1:]))
        sources = set()
        for revision, key in enumerate(STARTS, 1):
            if revision > 1 and key not in exported:
                continue
            with self.subTest(key=key):
                settings = inputs(root, '1280x800', key)
                path = settings.package
                actual = read(path/'zone.json')
                if key == 'crowsack-yard':
                    self.assertEqual(actual['spawn'][::2], [places[key][0], places[key][1]+31])
                else:
                    self.assertEqual(actual['spawn'][::2], places[key])
                self.assertEqual(dict(actual, spawn=baseline['spawn']), baseline)
                world = read(path/'world/world.manifest.json')
                # Campaign Millhaven has its own base revision. The alternate
                # start IDs 2–9 are stable across the two local builders.
                story_base = key == 'millhaven' and (root/'campaign-bindings.json').is_file()
                self.assertEqual(world['revision'], 10 if story_base else revision)
                for profile in ('quest', 'dialogue'):
                    relative = f'world/gameplay/{profile}.json'
                    self.assertEqual((path/relative).read_bytes(), (PACKAGE/relative).read_bytes())
                areas = 'world/gameplay/quest_areas.json'
                self.assertEqual(read(path/areas), dict(read(PACKAGE/areas), revision=world['revision']))
                self.assertEqual(world['visual_sha256'], rendering)
                if (root/'yards.json').exists():
                    abilities = read(path/'world/gameplay/abilities.json')['abilities']
                    combo, = [a for a in abilities if a['id'] == 'theia.dev.sword-slash']
                    self.assertEqual(combo['strike_offsets_ms'], [430, 1080, 1960])
                nav = read(path/'navigation/navigation.manifest.json')
                self.assertLessEqual(len(nav['tiles']), 4096)
                # Supplemental access tiles can surround a new starting position.
                base = {tuple(t['id']) for t in tiles}
                here = {tuple(t['id']) for t in nav['tiles']}
                self.assertTrue(base <= here)
                sx, _, sz = actual['spawn']
                for tx, tz in here - base:
                    self.assertLessEqual(max(abs(tx-sx//128), abs(tz-sz//128)), 1)
                self.assertNotIn(bytes(nav['source']), sources)
                sources.add(bytes(nav['source']))
                report = read(path/'population-export.json')['population_export']
                self.assertTrue(report['passed'])
                self.assertEqual(len(report['escorts']), 1)
                wolves = sum(len(e['wolf_spawn_feet']) for e in report['escorts'])
                self.assertEqual(wolves, 3)
                enemies, animals = admitted_field(path, actual, report)
                if digest is not None:
                    self.assertEqual(sha256((path/'field-enemies.json').read_bytes()).digest(), digest)
                groups = [g for g in actual['spawn_groups'] if g['enabled']]
                self.assertEqual(report['count'], sum(g['target_alive'] for g in groups)
                                 + wolves + len(enemies) + len(animals))
                self.assertEqual(len(report['enemy_spawns']), len(enemies)
                                 + sum(g['target_alive'] for g in groups if g.get('model')))
                self.assertEqual(len(report['wildlife']), len(animals) + sum(
                    g['target_alive'] for g in groups if g['creature'].startswith('theia.wildlife.')))

    def test_terrain_markers_chart_and_bound_model_data_match_the_export(self):
        root = PACKAGE.parent
        blank = read(root/'blank.zone.json')
        for field in ('markers', 'objects', 'paths', 'plants', 'quest_areas', 'scenery', 'spawn_groups'):
            self.assertFalse(blank.get(field), field)
        self.assertFalse(blank['imported_terrain'].get('journal'))
        survey = read(root/'survey.json')
        self.assertFalse(survey['roads'] or survey['contacts'])
        zone = read(root/'realm.zone.json')
        terrain = zone['imported_terrain']
        grading = root/'yards.json' if (root/'yards.json').exists() else root/'sculpt.json'
        self.assertEqual(terrain['identity'], read(grading)['identity'])
        self.assertEqual(sum(map(len, terrain['journal'])), survey['painted'])
        self.assertFalse(zone['objects'])
        chart = read(root/'map/overview.json')
        self.assertEqual(chart['terrain_identity'], terrain['identity'])
        self.assertEqual(chart['regions'], terrain['regions']['map']['names'])
        self.assertEqual(len(chart['regions']), 7)
        sites = read(root/'waysides.json')
        estates = [s for s in sites if s.get('big')]
        self.assertEqual(len(sites) - len(estates), 65)
        self.assertEqual(sum(p['major'] for p in chart['landmarks']), 7)
        self.assertEqual(len(chart['landmarks']), 85 if estates else 37)
        self.assertEqual(len({p['name'] for p in chart['landmarks']}), len(chart['landmarks']))
        self.assertTrue(all(0 < len(p['name'].encode()) <= 64 and len(p['description'].encode()) <= 256
                            for p in chart['landmarks']))
        self.assertEqual(bytes(chart['local_chart_sha256']), sha256((root/'map/local.png').read_bytes()).digest())
        catalog = read(root/'scenery/catalog.json')
        for item in [*catalog['assets'], catalog['regional_layer']]:
            data = (root/'scenery'/item['file']).read_bytes()
            self.assertEqual(len(data), item['bytes'])
            self.assertEqual(sha256(data).hexdigest(), item['sha256'])
        layer = read(root/'scenery'/catalog['regional_layer']['file'])
        self.assertEqual(layer['origin'], zone['origin'])
        self.assertEqual(layer['terrain_identity'], terrain['identity'])
        self.assertEqual(set(layer['assets']), {node['asset'] for node in zone['scenery']})
        self.assertTrue(all(0 <= row[0] < len(layer['assets']) for row in layer['instances']))
        export = read(PACKAGE/'world/export.json')
        self.assertEqual(export['scenery']['placements'], len(zone['scenery']))
        self.assertEqual(export['regional_layer']['placements'], len(layer['instances']))
        self.assertEqual(sum(survey['counts'].values()), len(zone['scenery']) + len(layer['instances']))
        self.assertEqual(export['regional_layer']['trunks'], len(layer['trunks']))
        self.assertEqual(export['regional_layer']['static_bodies'], len(layer['objects']))
        self.assertEqual(export['regional_layer']['lights'], len(layer['lights']))
        self.assertGreaterEqual(len(export['npc_contacts']), 64)
        contacts = read(PACKAGE/'world/gameplay/dialogue.json')['contacts']
        self.assertEqual({c['npc'] for c in contacts}, {c['npc'] for c in export['npc_contacts']})
        self.assertGreaterEqual(len(read(PACKAGE/'world/gameplay/quest.json')['quests']), 32)
        self.assertTrue(read(PACKAGE/'population-export.json')['population_export']['passed'])

    def test_every_estate_has_a_track_and_its_staff_are_at_their_assigned_stations(self):
        root = PACKAGE.parent
        sites = read(root/'waysides.json')
        if not (root/'yards.json').exists() and not any('seats' in s or s.get('big') for s in sites):
            self.skipTest('predates the staffed waysides')
        estates = [s for s in sites if s.get('big')]
        self.assertEqual(len(sites), 107)
        self.assertEqual(len({s['title'] for s in estates}), 42)
        chart = read(root/'map/overview.json')
        pins = {row['name']:row['xz'] for row in chart['landmarks']}
        self.assertTrue(WARDS.keys() <= pins.keys())
        names = {(s['x'], s['z']):s['title'] for s in sites}
        for title, xz in pins.items():
            if tuple(xz) in names:
                self.assertEqual(names[tuple(xz)], title)
        self.assertEqual(Counter((s['region'], s['inland']) for s in estates),
                         {(r['id'], inland):3 for r in chart['regions'] for inland in (False, True)})
        zone = read(PACKAGE/'zone.json')
        roads = {p['name']:p['points'] for p in zone['paths'] if p['kind'] == 'road'}
        for site in estates:
            title, x, z = site['title'], site['x'], site['z']
            self.assertEqual(pins[title], [x, z])
            track = roads[title + ' track']
            self.assertGreater(len(track), 1)
            self.assertLess(math.dist(track[-1][::2], (x, z)), 35, title)
            self.assertEqual(len(site['seats']), 0 if site['landmark'] in ('abbey', 'barrows') else 3, title)
        contacts = read(PACKAGE/'world/export.json')['npc_contacts']
        city = [r['feet'][::2] for r in contacts if r['npc'].startswith('theia.covenant.city-')]
        self.assertEqual(len(city), 12)
        for name in WARDS:
            self.assertTrue(any(math.dist(pins[name], p) < .3 for p in city), name)
        residents = [r['feet'][::2] for r in contacts if r['npc'].startswith('theia.covenant.road-')]
        seats = [p for s in sites for p in s.get('seats', [])]
        self.assertEqual(len(residents), len(seats))
        for seat in seats:
            self.assertEqual(sum(math.dist(seat, p) < .3 for p in residents), 1, seat)
        groups = {g['id']:g for g in zone['spawn_groups'] if g['enabled']}
        enemies = Counter(s['group'] for s in read(PACKAGE/'population-export.json')['population_export']['enemy_spawns'])
        for site in sites:
            if site['landmark'] in ('abbey', 'barrows', 'ruined', 'ford', 'pyre'):
                self.assertTrue(site['groups'], site['title'])
                for group in site['groups']:
                    self.assertIn(groups[group]['model'].split('.')[2], ('skeleton', 'zombie'))
                    self.assertEqual(enemies[group], groups[group]['target_alive'])


if __name__ == '__main__':
    unittest.main()
