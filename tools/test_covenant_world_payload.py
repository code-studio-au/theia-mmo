"""Portable Covenant server and client runtime contracts."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from covenant_world_payload import digest, proof, stage
from theia_playtest_profile import CATALOGS


class WorldPayload(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.source = Path(temp.name).resolve() / 'playtest'
        self.output = self.source.parent / 'release'

        def put(name, value):
            path = self.source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            data = value if isinstance(value, bytes) else json.dumps(value).encode()
            path.write_bytes(data)
            return list(digest(data))

        terrain_id = [7] * 32
        put('world/authored.world.json', dict(imported=dict(directory='heightfield', identity=terrain_id)))
        put('world/world.manifest.json', dict(visual_sha256=put('world/terrain.glb', b'visual'),
                                             collision_sha256=put('world/terrain.json', {})))
        put('world/heightfield/terrain.manifest.json', dict(
            chunk_origin=[0, 0], chunks_xz=[1, 1],
            tiles=[put('world/heightfield/tile_0_0.height', b'height')]))
        put('world/heightfield/surface.manifest.json', dict(
            grass_digest=put('world/heightfield/grass.glb', b'grass'),
            hashes=[put('world/heightfield/tile_0_0.surface', b'meadow')]))
        put('navigation/navigation.manifest.json', dict(
            source=[8]*32, tiles=[dict(id=[0, 0], sha256=put('navigation/tile_0_0.nav.json', {}))]))
        catalog = {role: role + '.json' for role in [*CATALOGS.values(), 'creature']}
        put('world/gameplay/gameplay.manifest.json', dict(catalog, schema=21))
        for name in catalog.values():
            put('world/gameplay/' + name, {})

        put('zone.json', dict(
            imported_terrain=dict(package='/home/local/terrain', identity=terrain_id),
            spawn_groups=[
                dict(enabled=True, creature='theia.dev.creature', model='theia.foe.goblin.3'),
                dict(enabled=True, creature='theia.wildlife.fox'),
                dict(enabled=False, creature='theia.wildlife.goat')]))
        put('population.json', dict(schema=4, field_enemy_patrols=True))
        put('creature.json', {})
        put('creature.glb', b'wolf')
        put('enemies/goblin.glb', b'foe')
        put('enemies/goblin.png', b'portrait')
        put('wildlife/fox.glb', b'fox')
        put('field-enemies.json', [[1, 1, 0, 2]])
        self.original = proof(self.source, [9]*32)
        put('population-export.json', dict(population_export=dict(
            passed=True, count=3, world_directory='/home/local/terrain', **self.original)))
        for extra in ['world/authoring.zone.json', 'world/export.json', 'private.json',
                      'wildlife/goat.glb', 'world/heightfield/debug.json', 'navigation/unused.json']:
            put(extra, b'authoring-only')

    def test_stages_portable_runtime_and_rebinds_only_input_bytes(self):
        report = stage(self.source, self.output)
        self.assertEqual(report, dict(count=3, **proof(self.output, [9]*32)))
        self.assertNotEqual(report['population_identity'], self.original['population_identity'])
        self.assertIn('/home/local', (self.source/'zone.json').read_text())
        for path in self.output.rglob('*'):
            if path.is_file():
                self.assertNotIn(b'/home/local', path.read_bytes())
                self.assertNotIn(b'authoring-only', path.read_bytes())
        self.assertEqual(json.loads((self.output/'population-export.json').read_bytes()),
                         dict(population_export=report))
        with self.assertRaises(FileExistsError):
            stage(self.source, self.output)

    def test_changed_export_is_never_recertified(self):
        for name in ['zone.json', 'field-enemies.json', 'enemies/goblin.png',
                     'world/heightfield/tile_0_0.height', 'navigation/tile_0_0.nav.json']:
            with self.subTest(name=name):
                path = self.source / name
                data = path.read_bytes()
                path.write_bytes(data + b' ')
                with self.assertRaises(ValueError):
                    stage(self.source, self.output)
                self.assertFalse(self.output.exists())
                path.write_bytes(data)

    def test_rejects_source_links_even_with_matching_bytes(self):
        file = self.source / 'creature.glb'
        external = self.source.parent / 'other.glb'
        file.rename(external)
        file.symlink_to(external)
        with self.assertRaisesRegex(ValueError, 'regular runtime file'):
            stage(self.source, self.output)
        self.assertFalse(self.output.exists())
