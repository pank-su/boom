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

    def test_control_ports_must_finish_each_view(self):
        for engine, tag in [('PrBoom+', 'PRPLUS'), ('DSDA-Doom', 'DSDA')]:
            good = f'BOOM_{tag} 350 350 320 200 1 77\n'
            self.assertIsNone(signature(engine, 0, good, 350))
            for bad in (good*2, good.replace('350 350','350 349'), good.replace('320','640'),
                        good.replace('1 77','1 0'), good.replace(tag,'WOOF'), 'timed 350 gametics in 9 realtics'):
                with self.subTest(engine=engine,bad=bad), self.assertRaises(RuntimeError):
                    signature(engine, 0, bad, 350)
            with self.assertRaises(RuntimeError):
                signature(engine, 255, good, 350)

    def test_demo3_and_prefix_boundaries(self):
        from run import demo_prefix
        header = bytes([109, 3, 1, 22, 0, 0, 0, 0, 0, 1, 0, 0, 0])
        for n in (350, 700):
            body = bytes([1, 128, 0, 0])*n
            clip = header + body + b'\x80'
            self.assertEqual(demo_prefix(clip, n, 'MAP22'), clip)
            for broken in (clip[:-1], header + b'\x80'+body[1:] + b'\x80',
                           header[:10]+b'\x01'+clip[11:], header[:3]+b'\x03'+clip[4:]):
                with self.assertRaises(ValueError):
                    demo_prefix(broken, n, 'MAP22')

    def test_counted_classic_controls_reject_startup_frame_loss(self):
        timer = 'timed 350 gametics in 9 realtics (1361.111 fps)\n'
        for engine, tag in [('doomgeneric', 'DG'), ('Chocolate Doom', 'CHOC')]:
            good = f'BOOM_{tag} 350 350 320 200 1 77\n'
            self.assertIsNone(signature(engine, 255, good+timer, 350, checked_classic=True))
            for log in (timer, good, good+good+timer, good.replace('350 350','350 349')+timer,
                        good.replace('1 77', '1 0')+timer, good+timer.replace('350','700')):
                with self.assertRaises(RuntimeError):
                    signature(engine, 255, log, 350, checked_classic=True)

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
