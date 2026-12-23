"""Compare two release binaries using matching demo inputs, without capture overhead."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import statistics
import subprocess
import tempfile
import time

from run import signature, take_clip


def measure(games, wad, level, args, commands):
    data = [[], []]
    results = set()
    for iteration in range(13):
        for i in ([0, 1] if iteration % 2 else [1, 0]):
            begin = time.perf_counter_ns()
            output = subprocess.check_output([games[i], wad, level, *args], text=True, timeout=40)
            elapsed = time.perf_counter_ns() - begin
            line = output.splitlines()[-1]
            if level == 'E1M6':
                signature('BOOM', 0, output, commands)
            elif not re.fullmatch(r'frames=420 ns=\d+ checksum=\d+ kills=\d+ hp=[1-9]\d* ammo=\d+', line):
                raise RuntimeError(line)
            results.add(re.sub(r'\bns=\d+ ', '', line))
            if iteration:
                data[i].append(elapsed)
    if len(results) != 1:
        raise ValueError(f'Game state or checksum mismatch: {results}')
    a, b = [statistics.median(v) for v in data]
    return {'state': results.pop(), 'before_ns': data[0], 'after_ns': data[1],
            'faster_pairs': sum(x>y for x,y in zip(*data)),
            'median_ms': [round(a/1e6, 3), round(b/1e6, 3)],
            'time_reduction_pct': round(100*(1-b/a), 2)}


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--commands', choices=(350, 700), default=350, type=int)
    for key in ('before', 'after', 'wad'):
        ap.add_argument(key, type=lambda s: Path(s).resolve(strict=True))
    ns = ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        lmp = Path(tmp)/'clip.lmp'
        lmp.write_bytes(take_clip(ns.wad, ns.commands))
        inputs = [('E1M1', ['bench']), ('E1M6', ['timedemo', lmp])]
        result = {level: measure([ns.before, ns.after], ns.wad, level, args, ns.commands)
                  for level, args in inputs}
        result['sha256'] = {key:hashlib.sha256(path.read_bytes()).hexdigest()
                            for key,path in [('before', ns.before), ('after', ns.after), ('wad', ns.wad), ('clip', lmp)]}
        result.update(commands=ns.commands, warmups=1, pairs=12, metric='process wall time including startup')
        print(json.dumps(result, indent=2))
