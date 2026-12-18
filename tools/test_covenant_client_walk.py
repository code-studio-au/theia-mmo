"""Offline checks for the keyboard walk used by the Linux Q001 smoke test."""
import math
import sys
from unittest import SkipTest, TestCase
from unittest.mock import Mock, call, patch

if sys.platform != 'linux':
    raise SkipTest('The X11 input driver is Linux-only')

import qualify_covenant as client


class OpeningWalk(TestCase):
    def setUp(self):
        self.goal = [5759., 45.41, 8512.]
        self.actor = {'npc': 'theia.covenant.brenna', 'global': self.goal,
                      'rendered_global': self.goal, 'screen': [615, 310]}
        self.sample = dict(contacts=[self.actor], window=[1280, 800],
                           rendered_body=[5739.69, 45.49, 8491.6])
        self.desktop = Mock()

    def walk(self):
        return client.walk_to_opening_contact(self.desktop, lambda: self.sample, self.actor['npc'])

    @patch.object(client.time, 'sleep', return_value=None)
    def test_approaches_brenna_from_south_with_delayed_key_release(self, _sleep):
        position = self.sample['rendered_body']

        def step(key):
            axis, direction = {'e': (0, 1), 's': (2, 1), 'w': (2, -1), 'q': (0, -1)}[key]
            position[axis] += direction * .5
            if 5751 <= position[0] <= 5755:
                self.assertGreater(position[2], 8514, 'Crossed the blocked approach')

        def advance(until, _timeout):
            key, down = self.desktop.key_state.call_args.args
            self.assertTrue(down)
            for _ in range(80):
                if until():
                    step(key)
                    return
                step(key)
            self.fail('Walk failed to converge')

        with patch.object(client, 'wait', side_effect=advance):
            self.assertEqual(self.walk()['npc'], self.actor['npc'])
        self.assertLessEqual(math.dist(position, self.goal), 3)
        self.assertEqual(self.desktop.key_state.call_args_list,
                         [call(key, down) for key in 'sew' for down in (True, False)])

    def test_stall_names_contact_and_releases_movement_key(self):
        with patch.object(client, 'wait', side_effect=TimeoutError):
            with self.assertRaisesRegex(RuntimeError, 'brenna stalled.*holding s'):
                self.walk()
        self.desktop.key_state.assert_called_with('s', False)

    def test_offscreen_contact_cannot_pass(self):
        self.sample['rendered_body'] = self.goal
        self.actor['npc'] = 'theia.people.darian'
        self.actor['screen'] = [1280, 310]
        with self.assertRaisesRegex(RuntimeError, 'outside the viewport'):
            self.walk()
