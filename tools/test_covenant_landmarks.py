"""Guard the material and geometry checks without requiring any licensed artwork."""
import unittest

import numpy as np

from covenant_landmarks import ALPINE_STONE, CART, MILL, material_error, source_materials, validate_rig


class LandmarkTests(unittest.TestCase):
    def test_missing_atlas_and_invisible_surfaces_fail_before_staging(self):
        def surface(mode, alpha, textured=True):
            pbr = dict(baseColorFactor=[1, 1, 1, alpha])
            if textured:
                pbr['baseColorTexture'] = dict(index=0)
            return dict(alphaMode=mode, pbrMetallicRoughness=pbr)

        self.assertIn('Untextured', material_error(surface('OPAQUE', 1, False)))
        self.assertIn('Masked-out', material_error(surface('MASK', 0)))
        self.assertIn('Invisible', material_error(surface('BLEND', 0, False)))
        self.assertIn('Untextured', material_error(surface('BLEND', 1, False)))
        self.assertIsNone(material_error(surface('OPAQUE', 1)))
        self.assertIsNone(material_error(surface('MASK', 0.5)))
        self.assertIsNone(material_error(surface('BLEND', 0.3, False)))  # Clear water.

    def test_alpine_cliffs_use_stone_from_their_own_material_directory(self):
        source = dict(materials=['Materials/Triplanar_Glacier_01.mat'])
        for key, name in ALPINE_STONE.items():
            self.assertEqual(source_materials(key, source), [f'Materials/{name}.mat'])
            with self.assertRaisesRegex(ValueError, 'Unexpected Alpine material'):
                source_materials(key, dict(materials=['Other.mat']))
        self.assertEqual(source_materials(MILL, source), source['materials'])

    def test_rotor_and_wheels_need_to_reach_their_mounts(self):
        # Projection ranges model the assembled parts at native metre scale.
        tower = np.array([[-2.88, -1.98, -4.70], [2.86, 2, 2.13], [0, 8.31, 0]])
        blades = np.array([[-4.75, 1.39, 3.09], [4.72, 6.25, 1.40], [0, 10.98, 3]])
        validate_rig(MILL, np.stack([tower, blades]))
        with self.assertRaisesRegex(ValueError, 'Windmill.*on Z'):
            validate_rig(MILL, np.stack([tower, blades + [0, 6.2535, 2.5306]]))

        bed = np.array([[-0.94, 0.38, -0.93], [0.94, 0.84, 2.29], [0, 1.32, 0]])
        wheel = np.array([[0.68, 0, 0], [0.88, 0.48, -0.48], [0.78, 0.96, 0.48]])
        validate_rig(CART, np.stack([bed, wheel]))
        with self.assertRaisesRegex(ValueError, 'Cart.*on X'):
            validate_rig(CART, np.stack([bed, wheel + [0.75, 0.479, 0]]))


if __name__ == '__main__':
    unittest.main()
