"""Fail on any difference before tic zero, including record count and order."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
import subprocess
import tempfile

FIELDS = {
    'ACT': 'type x y z angle floor ceiling lastlook tics reaction ambush hp'.split(),
    'SEC': 'id floor ceiling light special'.split(),
    'START': 'actors sectors prng kills items secrets'.split(),
}
WADS = ['7323bcc168c5a45ff10749b339960e98314740a734c30d4b9f3337001f9e703d',
        'a8772e088847032510d97ba2312406a6998f21cbab44d4ff10696faa9c0ecd4b']


def read_state(command, home, idle):
    env = dict(os.environ, HOME=home, XDG_DATA_HOME=home, BOOM_COMPARE_START='1')
    env.pop('BOOM_COMPARE_IDLE', None)
    if idle:
        env['BOOM_COMPARE_IDLE'] = '1'
    result = subprocess.run(command, cwd=home, env=env, capture_output=True, timeout=30, check=True)
    # Allow startup diagnostics only before the protocol: ACT+ SEC+ START.
    rows = {tag: [] for tag in FIELDS}
    phase = None
    successors = {None: ('ACT',), 'ACT': ('ACT', 'SEC'), 'SEC': ('SEC', 'START'), 'START': ()}
    for number, raw in enumerate(result.stdout.split(b'\n'), 1):
        if not raw:
            continue
        words = raw.split(b' ')
        if words[0] not in (b'ACT', b'SEC', b'START'):
            if phase is None and not raw.lstrip().startswith((b'ACT', b'SEC', b'START')):
                continue
            raise ValueError(f'Unexpected startup output at line {number}')
        tag = words[0].decode('ascii')
        if tag not in successors[phase]:
            raise ValueError(f'Unexpected {tag} after {phase} at line {number}')
        if len(words) != 1+len(FIELDS[tag]) or any(
                not re.fullmatch(rb'0|-?[1-9][0-9]{0,9}', token) for token in words[1:]):
            raise ValueError(f'Bad {tag} row at line {number}')
        phase = tag
        rows[tag].append(list(map(int, words[1:])))
    if len(rows['START']) != 1 or not rows['ACT'] or not rows['SEC']:
        raise ValueError('Missing startup records: '+str(command))
    if rows['START'][0][:2] != [len(rows['ACT']), len(rows['SEC'])]:
        raise ValueError('Header and table lengths disagree')
    if [r[0] for r in rows['SEC']] != list(range(len(rows['SEC']))):
        raise ValueError('Bad sector order')
    return rows


def compare(port, oracle, wad, level, skill, home, idle):
    warp = [str(int(level[3:]))] if level.startswith('MAP') else [level[1], level[3]]
    ref = read_state([oracle, '-iwad', wad, '-skill', str(skill), '-warp', *warp,
                      '-nosound', '-nogui', '-noblit', '-nomouse'], home, idle)
    actual = read_state([port, wad, level, 'idle' if idle else 'start', str(skill)], home, idle)
    errors = {}
    for tag in FIELDS:
        if len(ref[tag]) != len(actual[tag]):
            errors[tag+'.count'] = [len(ref[tag]), len(actual[tag])]
        for i, (a, b) in enumerate(zip(ref[tag], actual[tag])):
            if a == b:
                continue
            for key, x, y in zip(FIELDS[tag], a, b):
                if x != y:
                    errors.setdefault(tag+'.'+key, [i, x, y])
    return {'level': level, 'skill': skill, 'actors': len(ref['ACT']), 'sectors': len(ref['SEC']),
            'first_errors': errors}


def main():
    parser = argparse.ArgumentParser()
    for name in ('port', 'oracle', 'phase1', 'phase2'):
        parser.add_argument(name, type=lambda s: Path(s).resolve(strict=True))
    parser.add_argument('--skill', type=int, choices=range(1, 6), default=3)
    parser.add_argument('--idle', action='store_true', help='execute one all-zero command before comparing')
    args = parser.parse_args()
    rows = []
    groups = [[f'E{i}M{j}' for i in range(1, 5) for j in range(1, 10)], [f'MAP{i:02}' for i in range(1, 33)]]
    for wad, expected, levels in zip((args.phase1, args.phase2), WADS, groups):
        if hashlib.sha256(wad.read_bytes()).hexdigest() != expected:
            raise ValueError('Expected paired Freedoom 0.13.0 IWADs')
        for level in levels:
            with tempfile.TemporaryDirectory() as home:
                rows.append(compare(args.port, args.oracle, wad, level, args.skill, home, args.idle))
    failed = sum(bool(r['first_errors']) for r in rows)
    print(json.dumps({'checked': len(rows), 'failed': failed, 'tics': int(args.idle), 'rows': rows}, indent=2))
    if failed or len(rows) != 68:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
