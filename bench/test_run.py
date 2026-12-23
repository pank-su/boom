"""A shorter live prefix may not relax the timedemo success checks."""
import unittest
from run import signature, take_clip
from pathlib import Path
from tempfile import TemporaryDirectory


class Prefix(unittest.TestCase):
    def test_level_and_command_count_are_pinned(self):
        with TemporaryDirectory() as d:
            bad = Path(d)/'freedoom2.wad'
            bad.write_bytes(b'not an IWAD')
            for level in ('E1M6', 'MAP03', 'MAP01'):
                with self.subTest(level=level), self.assertRaises(ValueError):
                    take_clip(bad, 350, level)
            with self.assertRaisesRegex(ValueError, '350 or 700'):
                take_clip(bad, 351, 'MAP03')

    def test_immediate_renderer_requires_a_join_for_each_command(self):
        log = 'frames=350 ns=10 checksum=924 moving=270 simulated=350 kills=1 hp=75 secrets=0\n'
        marker = 'immediate_frames=350\n'
        for prefix in ('', marker*2, 'immediate_frames=349\n'):
            with self.subTest(prefix=prefix), self.assertRaises(RuntimeError):
                signature('BOOM', 0, prefix+log, 350, immediate=True)
        self.assertEqual(signature('BOOM', 0, marker+log, 350, immediate=True), ('924', 270, 75))
        with self.assertRaises(RuntimeError):
            signature('BOOM', 0, marker+log, 350)

    def test_woof_requires_every_classic_frame_and_live_completion(self):
        log = 'BOOM_WOOF 350 350 320 200 1 82\n'
        self.assertIsNone(signature('Woof', 0, log, 350))
        for bad in (log*2, 'timed 350 gametics in 7 realtics\n', log.replace('350 350','350 349'),
                    log.replace('320 200','640 400'), log.replace('1 82','0 82'), log.replace('1 82','1 0')):
            with self.subTest(bad=bad), self.assertRaises(RuntimeError):
                signature('Woof', 0, bad, 350)
        with self.assertRaises(RuntimeError):
            signature('Woof', 255, log, 350)

    def test_exact_live_interval(self):
        log = 'frames=350 ns=10 checksum=924 moving=270 simulated=350 kills=1 hp=75 secrets=0\n'
        self.assertEqual(signature('BOOM', 0, log, 350), ('924', 270, 75))
        for bad in (log.replace('hp=75', 'hp=0'), log.replace('simulated=350','simulated=349'),
                    log.replace('moving=270','moving=0'), log+log, '1'+log):
            with self.subTest(bad=bad), self.assertRaises(RuntimeError):
                signature('BOOM', 0, bad, 350)
        with self.assertRaises(RuntimeError):
            signature('BOOM', 0, log, 700)

    def test_expected_reference_completion(self):
        log = 'timed 350 gametics in 7 realtics (1750.000000 fps)\n'
        self.assertIsNone(signature('doomgeneric', 255, log, 350))
        for code, text in [(255, ''), (1, log), (0, log+log), (0, log.replace('350','700'))]:
            with self.subTest(code=code, text=text), self.assertRaises(RuntimeError):
                signature('doomgeneric', code, text, 350)


if __name__ == '__main__':
    unittest.main()
