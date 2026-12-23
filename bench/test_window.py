import unittest
from run import frame_window

class Window(unittest.TestCase):
    def test_exact_consecutive_window(self):
        good='FRAME_WINDOW 350 349 12345678\n'
        self.assertEqual(frame_window(good,350),12345678)
        for bad in (good+good, '', good.replace('350','349'), good.replace('349','350'),
                    good.replace('12345678','0'), good.replace('12345678','-1')):
            with self.subTest(bad=bad), self.assertRaises(RuntimeError):
                frame_window(bad,350)
