import unittest
from run import signature


class Standalone(unittest.TestCase):
    def test_require_the_right_port_and_all_live_views(self):
        for name, tag in [('PureDOOM','PURE'), ('Headless Doom','HEADLESS')]:
            good = f'BOOM_{tag} 350 350 320 200 1 108\n'
            for log in ('timed 350 gametics in 2 realtics\n', good*2,
                        good.replace(tag,'WOOF'), good.replace('350 350','350 349'),
                        good.replace('320 200','288 200'), good.replace('1 108','0 108'),
                        good.replace('108','0')):
                with self.subTest(name=name, log=log), self.assertRaises(RuntimeError):
                    signature(name, 0, log, 350)
            with self.assertRaises(RuntimeError):
                signature(name, 255, good, 350)
            self.assertIsNone(signature(name, 0, good, 350))
