"""Protocol tests for Python's read_state; no engine executable needed."""
import inspect
import subprocess
import unittest
from unittest.mock import patch

from starts import read_state


ACT = b'ACT 1 0 0 0 0 0 8388608 0 -1 0 0 100'
SEC = b'SEC 0 0 8388608 160 0'
END = b'START 1 1 1 0 0 0'


def decode(*lines):
    sample = subprocess.CompletedProcess(['fixture'], 0, b'\n'.join(lines)+b'\n', b'')
    with patch('starts.subprocess.run', return_value=sample):
        options = {'idle': False} if 'idle' in inspect.signature(read_state).parameters else {}
        return read_state(['fixture'], '.', **options)


class ProtocolTests(unittest.TestCase):
    def test_valid(self):
        got = decode(b'engine startup', ACT, b'', SEC, END)
        self.assertEqual(got['START'][0], [1, 1, 1, 0, 0, 0])

    def test_global_order(self):
        for lines in [(SEC, ACT, END), (END, ACT, SEC), (ACT, END, SEC),
                      (ACT, SEC, ACT, b'START 2 1 1 0 0 0')]:
            with self.subTest(lines=lines), self.assertRaises(ValueError):
                decode(*lines)

    def test_bad_rows(self):
        for lines in [(ACT, SEC), (ACT, SEC, END, END), (ACT, SEC, END, ACT),
                      (ACT, SEC, b'START 2 1 1 0 0 0'), (ACT, b'SEC 1 0 8388608 160 0', END),
                      (ACT, b'UNKNOWN 0', SEC, END), (ACT, SEC, END, b'trailing garbage'),
                      (ACT, SEC, b'START 1 1 1 0 0 0_0')]:
            with self.subTest(lines=lines), self.assertRaises(ValueError):
                decode(*lines)


if __name__ == '__main__':
    unittest.main()
