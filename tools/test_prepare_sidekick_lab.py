import math
from pathlib import Path
import tempfile
import unittest

import yaml
from prepare_sidekick_lab import body_weights, colour, digest, paint_palette, part_slot


class SidekickSourceTests(unittest.TestCase):
    def test_colour_scalars_retain_digit_only_hex_and_leading_zeroes(self):
        data = yaml.load('MainColor: 001234\nOther: 123456\n', Loader=yaml.BaseLoader)
        self.assertEqual(colour(data['MainColor']), [0, 18, 52])
        self.assertEqual(colour(data['Other']), [18, 52, 86])
        for value in [123456, 'FF', 'GG0000', '#FF0000']:
            with self.assertRaises(ValueError):
                colour(value)

    def test_source_body_ranges_and_serialized_defaults(self):
        self.assertEqual(body_weights({}), [.75, .75, 0.])
        self.assertEqual(body_weights({'BodyTypeValue': '-100', 'MuscleValue': '100',
                                       'BodySizeValue': '-50'}), [0., 1., -.5])
        for value in [101, -101, math.nan, math.inf]:
            with self.assertRaises(ValueError):
                body_weights({'BodyTypeValue': value})

    def test_palette_cell_orientation_and_no_adjacent_writes(self):
        base = bytes([77]) * 4096
        properties = [{'id': 4, 'u': 2, 'v': 3}]
        result = paint_palette(base, properties, {'4': [12, 34, 56]})
        changed = set()
        for x in [4, 5]:
            for y in [24, 25]:
                i = (y * 32 + x) * 4
                self.assertEqual(result[i:i+4], bytes([12, 34, 56, 255]))
                changed.update(range(i, i+4))
        self.assertTrue(all(v == 77 for i, v in enumerate(result) if i not in changed))
        with self.assertRaises(ValueError):
            paint_palette(base, properties, {'4': [-1, 0, 0]})

    def test_source_slot_and_changed_file_digest(self):
        self.assertEqual(part_slot('SK_HUMN_BASE_01_01HEAD_HU01'), 1)
        self.assertEqual(part_slot('SK_PIRT_CAPT_06_21FOTR_HU01'), 21)
        with self.assertRaises(ValueError):
            part_slot('SK_HUMN_BASE_01_99HEAD_HU01')
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'part.fbx'
            path.write_bytes(b'original')
            before = digest(path)
            path.write_bytes(b'changed')
            self.assertNotEqual(before, digest(path))


if __name__ == '__main__':
    unittest.main()
