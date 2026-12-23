"""Compare post-tic state against an instrumented, independent doomgeneric executable."""
import argparse
import json
import os
from pathlib import Path
import re
import struct
import hashlib
import subprocess
import tempfile

FIELDS = 'tic x y z mx my mz angle hp prng floor weapon'.split()


def trace(exe, args, folder, count):
    p = subprocess.run([exe, *args], env=dict(os.environ, HOME=folder), cwd=folder,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=100)
    lines = (p.stdout + b'\n' + p.stderr).decode(errors='replace').splitlines()
    rows = [list(map(int, row.split()[1:])) for row in lines if row.startswith('TRACE ')]
    if len(rows) != count or any(len(row) != len(FIELDS) or row[0] != i for i, row in enumerate(rows)):
        raise ValueError(f'Bad trace from {exe.name}: {len(rows)} rows; last lines {lines[-3:]}')
    if args[0] == '-iwad':
        if p.returncode not in (0, 255) or not any(re.search(fr'timed {count} gametics in [0-9]+ realtics', l) for l in lines):
            raise RuntimeError(lines[-4:])
    elif p.returncode:
        raise RuntimeError(lines[-4:])
    return rows


def demo(wad, count, peaceful):
    data = wad.read_bytes()
    n, directory = struct.unpack_from('<II', data, 4)
    if n > 1000000 or directory + 16*n > len(data):
        raise ValueError('Bad directory')
    for i in reversed(range(n)):
        start, length, name = struct.unpack_from('<II8s', data, directory + i*16)
        if name.rstrip(b'\0') == b'DEMO1':
            commands = bytearray(data[start:start+length])
            if len(commands) != 14+4*count or commands[0] != 109 or commands[7] or commands[-1] != 128:
                raise ValueError('Expected Freedoom 0.13.0 DEMO1')
            if peaceful:
                commands[7] = 1
            return commands
    raise ValueError('Missing DEMO1')


def compare(boom, oracle, wad, level, count, peaceful):
    commands = demo(wad, count, peaceful)
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder)/'sample.lmp').write_bytes(commands)
        reference = trace(oracle, ['-iwad', wad, '-timedemo', 'sample', '-nosound', '-nogui', '-noblit', '-nomouse'], folder, count)
        port = trace(boom, [wad, level, 'trace', 'sample.lmp'], folder, count)
    result = {}
    for i, key in enumerate(FIELDS[1:], 1):
        result[key] = next(([j, a[i], b[i]] for j, (a, b) in enumerate(zip(reference, port)) if a[i] != b[i]), None)
    exact = next((i for i, (a, b) in enumerate(zip(reference, port)) if a[1:8] != b[1:8] or a[10] != b[10]), count)
    return {'level':level, 'commands':count, 'nomonsters':peaceful, 'demo_sha256':hashlib.sha256(commands).hexdigest(), 'motion_prefix':exact, 'first_differences':result,
            'port_death':next((r[0] for r in port if r[8] <= 0), None),
            'reference_death':next((r[0] for r in reference if r[8] <= 0), None)}


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    for key in ('boom', 'oracle', 'phase1', 'phase2'):
        ap.add_argument(key, type=lambda s: Path(s).resolve(strict=True))
    arg = ap.parse_args()
    reports = [compare(arg.boom, arg.oracle, wad, level, count, peaceful)
               for wad, level, count in [(arg.phase1, 'E1M6', 7117), (arg.phase2, 'MAP03', 2664)]
               for peaceful in (False, True)]
    print(json.dumps(reports, ensure_ascii=False))
