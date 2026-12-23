"""Differential psprite fixtures. Never modify or publish the supplied IWAD."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import tempfile

from starts import WADS

FIELDS = 'tic weapon pending state left sx sy flash glow light refire down bullets shells cells rockets'.split()
ITEMS = {1: None, 2: None, 3: 2001, 4: 2002, 5: 2003, 6: 2004, 7: 2006, 8: 2005, 9: 82}


def fixture(wad, weapon, style):
    # Use one existing health bonus as an actual pickup, not an inventory cheat.
    data = bytearray(wad)
    n, directory = struct.unpack_from('<II', data, 4)
    lumps = [struct.unpack_from('<II8s', data, directory+16*j) for j in range(n)]
    marker = next(i for i, row in enumerate(lumps) if row[2].rstrip(b'\0') == b'MAP03')
    start, size, name = lumps[marker+1]
    things = list(struct.iter_unpack('<hhhhh', data[start:start+size]))
    if name.rstrip(b'\0') != b'THINGS' or things[22] != (528, 944, 0, 2014, 7):
        raise ValueError('Unexpected MAP03')
    x, y, _, _, _ = next(t for t in things if t[3] == 1)
    if ITEMS[weapon]:
        struct.pack_into('<hhhhh', data, start+220, x, y, 0, ITEMS[weapon], 7)
    # No monsters. Cross the pickup during the first movement; let the hand rise.
    demo = bytearray([109, 2, 1, 3, 0, 0, 0, 1, 0, 1, 0, 0, 0])
    for i in range(185):
        buttons = 4 if i == 16 and weapon == 1 else 0
        if i == 60 or (style == 'hold' and 60 < i < 114):
            buttons |= 1
        if i == 67 and style == 'switch':
            buttons |= 12 if weapon != 2 else 4
        demo.extend((1 if i == 0 else 0, 0, 0, buttons))
    demo.append(128)
    return data, demo


def sample(cmd, home, count, reference):
    env = dict(os.environ, HOME=str(home), XDG_DATA_HOME=str(home))
    for key in ('BOOM_COMPARE_IDLE', 'BOOM_COMPARE_START'):
        env.pop(key, None)
    run = subprocess.run(cmd, capture_output=True, env=env, cwd=home, timeout=40)
    if reference:
        if run.returncode not in (0, 255) or not re.search(rb'timed %d gametics in [0-9]+ realtics' % count, run.stderr+run.stdout):
            raise RuntimeError('Reference did not finish the expected commands')
    else:
        run.check_returncode()
    states, hp = [], []
    for row in run.stdout.splitlines():
        if row.startswith(b'WEAP '):
            if not re.fullmatch(rb'WEAP(?: (?:0|-?[1-9][0-9]{0,9})){15} (?:0|-?[1-9][0-9]{0,9})', row):
                raise ValueError('Malformed weapon trace')
            values = list(map(int, row.split()[1:]))
            if len(values) != len(FIELDS) or values[0] != len(states):
                raise ValueError('Weapon trace order')
            states.append(values)
        elif row.startswith(b'TRACE '):
            words = row.split()
            if len(words) != 13 or int(words[1]) != len(hp):
                raise ValueError('Player trace order')
            hp.append(int(words[9]))
    if len(states) != count or len(hp) != count or min(hp) <= 0:
        raise ValueError('Incomplete trace or player died')
    return states


def check(port, oracle, source, weapon, style):
    data, demo = fixture(source, weapon, style)
    count = (len(demo)-14)//4
    with tempfile.TemporaryDirectory() as name:
        home = Path(name)
        wad = home/'freedoom2.wad'
        wad.write_bytes(data)
        (home/'sample.lmp').write_bytes(demo)
        ref = sample([oracle, '-iwad', wad, '-timedemo', 'sample', '-nosound', '-nogui', '-noblit', '-nomouse'], home, count, True)
        got = sample([port, wad, 'MAP03', 'trace', 'sample.lmp'], home, count, False)
    attack = (5, 13, 21, 52, 60, 77, 84, 71, 35)[weapon-1]
    if ref[60][1] != weapon or ref[60][3] != attack:
        raise ValueError(f'Weapon {weapon} not active')
    if style == 'switch' and ref[-1][1] != (1 if weapon == 2 else 2):
        raise ValueError('Reference did not change weapon')
    errors = {}
    for i, (a, b) in enumerate(zip(ref, got)):
        for field, x, y in zip(FIELDS, a, b):
            if x != y:
                errors.setdefault(field, [i, x, y])
    return dict(weapon=weapon, style=style, commands=count, differences=errors)


def main():
    ap = argparse.ArgumentParser()
    for key in ('port', 'oracle', 'phase2'):
        ap.add_argument(key, type=lambda s: Path(s).resolve(strict=True))
    args = ap.parse_args()
    source = args.phase2.read_bytes()
    if hashlib.sha256(source).hexdigest() != WADS[1]:
        raise ValueError('Expected Freedoom Phase 2 0.13.0')
    rows = [check(args.port, args.oracle, source, weapon, style)
            for weapon in ITEMS for style in ('tap', 'hold', 'switch')]
    failures = sum(bool(r['differences']) for r in rows)
    print(json.dumps(dict(cases=len(rows), failed=failures, tics=sum(r['commands'] for r in rows), rows=rows), indent=2))
    if failures or len(rows) != 27:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
