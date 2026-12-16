"""Tree import guards that run without Unity archives or a Blender installation."""
import unittest

import numpy as np
from PIL import Image

from covenant_canopies import append, birch, mask_coverage, split


class CanopyTests(unittest.TestCase):
    def test_mixed_slot_partitions_original_faces_and_rejects_ambiguous_uvs(self):
        uv = np.array([[0, 0], [.19, 0], [0, .1], [0, 0], [1, 0], [0, 1]])
        faces = np.array([[3, 4, 5], [0, 1, 2]])
        bark, leaves = split(faces, uv)
        np.testing.assert_array_equal(bark, faces[1:])
        np.testing.assert_array_equal(leaves, faces[:1])
        uv[1, 0] = .25
        with self.assertRaisesRegex(ValueError, 'UV ranges'):
            split(faces, uv)

    def test_leaf_and_twig_masks_preserve_cutouts_in_the_staged_mip(self):
        image = Image.new('RGBA', (10, 10))
        image.paste((255, 255, 255, 64), (0, 0, 1, 7))
        self.assertEqual(mask_coverage(image, .25), .07)
        for invalid in [Image.new('RGB', (4, 4)), Image.new('RGBA', (4, 4), 'white'),
                        Image.new('RGBA', (4, 4), (50, 100, 150, 63))]:
            with self.assertRaises(ValueError):
                mask_coverage(invalid, .25)

    def test_birch_pigment_keeps_alpha_and_stream_alignment(self):
        pigments = {'_Leaf_Noise_Large_Color': dict(r=1, g=.25, b=.1),
                    '_Leaf_Base_Color': dict(r=.8, g=.5, b=.1),
                    '_Leaf_Noise_Color': dict(r=1, g=.7, b=0)}
        colors = birch(np.array([[0, 0, 0], [0, .65, 0], [0, 1, 0]]), pigments)
        np.testing.assert_array_equal(colors[:, 3], 255)
        self.assertTrue((np.diff(colors[:, 1].astype(int)) > 0).all())
        doc, data = dict(accessors=[], bufferViews=[]), bytearray()
        append(doc, data, np.array([0, 1, 2], '<u2'), 'indices')
        index = append(doc, data, colors, 'COLOR_0')
        self.assertEqual(doc['bufferViews'][index]['byteOffset'], 8)
        self.assertTrue(doc['accessors'][index]['normalized'])
        self.assertEqual(data[8:], colors.tobytes())


if __name__ == '__main__':
    unittest.main()
