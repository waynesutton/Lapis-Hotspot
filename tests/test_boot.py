import unittest
from unittest.mock import patch
import hotspot as h


class Boot(unittest.TestCase):
    def test_system_scene_cannot_launch(self):
        with patch.object(h, 'screen_ready', return_value=False), patch.object(h.sp, 'Popen') as child:
            self.assertIsNone(h.prompt({}, ('offline', 'wifi0'), False))
            child.assert_not_called()

    def test_only_window_is_ready(self):
        for mode in ('system-scene', 'suspended', 'booting', 'switcher', 'window'):
            with patch.object(h.sp, 'check_output', return_value=f'tsouuss 1 "{mode}"'):
                self.assertEqual(h.screen_ready(), mode == 'window')

    def test_child_outcomes(self):
        for code, expected in [(0, True), (10, False), (20, None), (-15, None), (1, None)]:
            with patch.object(h, 'screen_ready', return_value=True), patch.object(h.sp, 'Popen') as proc:
                proc.return_value.__enter__.return_value.returncode = code
                self.assertIs(h.prompt({}, ('offline','wifi0'), False), expected)

    def test_interrupted_then_dismissed(self):
        with patch.object(h,'load',return_value={}), patch.object(h,'state',return_value=('offline','wifi0')), patch.object(h,'request',side_effect=[None,False]) as req, patch.object(h.time,'sleep'), patch.object(h.time,'monotonic',side_effect=[0,5,15,20,35,60,120,180]):
            with self.assertRaises(StopIteration):
                h.watch()
            self.assertEqual(req.call_count,2)

    def test_interruption_never_activates(self):
        with patch.object(h,'state',return_value=('offline','wifi0')), patch.object(h,'safe',return_value=True), patch.object(h,'prompt',return_value=None), patch.object(h,'nm') as nm:
            self.assertIsNone(h.request({}))
            nm.assert_not_called()
