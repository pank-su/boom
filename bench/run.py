"""Compare process wall time on an identical, non-lethal short-tic input prefix."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import statistics
import struct
import subprocess
import tempfile
import time


def take_clip(wad):
    b = wad.read_bytes()
    if hashlib.sha256(b).hexdigest() != '7323bcc168c5a45ff10749b339960e98314740a734c30d4b9f3337001f9e703d':
        raise ValueError('Expected Freedoom 0.13.0 Phase 1')
    count, table = struct.unpack_from('<II', b, 4)
    for i in reversed(range(count)):
        pos, size, name = struct.unpack_from('<II8s', b, table+16*i)
        if name.rstrip(b'\0') == b'DEMO1' and size > 2813:
            return b[pos:pos+2813] + bytes([128])
    raise ValueError('Missing DEMO1')


def main():
    ap = argparse.ArgumentParser()
    for param in ['wad', 'boom', 'doomgeneric', 'chocolate']:
        ap.add_argument(param, type=Path)
    args = ap.parse_args()
    wad = args.wad.resolve()
    clip = take_clip(wad)
    switches = ['-iwad', str(wad), '-timedemo', 'clip', '-nosound', '-nogui', '-noblit', '-window', '-nomouse']
    commands = {'BOOM': [args.boom.resolve(), wad, 'E1M6', 'timedemo', 'clip.lmp'],
                'doomgeneric': [args.doomgeneric.resolve(), *switches],
                'Chocolate Doom': [args.chocolate.resolve(), *switches]}
    ns = {name: [] for name in commands}
    signatures = set()
    names = list(commands)
    with tempfile.TemporaryDirectory() as d:
        for name in names:
            root = Path(d)/name
            root.mkdir()
            (root/'clip.lmp').write_bytes(clip)
        for iteration in range(10):
            for name in names:
                home = Path(d)/name
                env = dict(os.environ, HOME=str(home), XDG_DATA_HOME=str(home), SDL_VIDEODRIVER='dummy',
                           SDL_AUDIODRIVER='dummy', SDL_RENDER_DRIVER='software')
                start = time.perf_counter_ns()
                p = subprocess.run(commands[name], cwd=home, env=env, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, timeout=60)
                elapsed = time.perf_counter_ns()-start
                log = p.stdout.decode(errors='replace')
                if name == 'BOOM':
                    ok = re.search(r'frames=700 ns=\d+ checksum=(\d+) moving=(\d+) simulated=700 kills=\d+ hp=(\d+)', log)
                    if p.returncode or not ok or int(ok[2]) == 0 or int(ok[3]) == 0:
                        raise RuntimeError(log[-450:])
                    signatures.add(ok[1])
                elif p.returncode not in (0, 255) or not re.search(r'timed 700 gametics in \d+ realtics', log):
                    raise RuntimeError(log[-450:])
                if iteration:
                    ns[name].append(elapsed)
            names = names[1:]+names[:1]
    if len(signatures) != 1:
        raise RuntimeError('Unstable BOOM checksum')
    print(json.dumps({'level':'E1M6','commands':700,'warmups':1,'runs':9,
        'metric':'process wall clock, including startup and shutdown; no screen wipe',
        'clip_sha256':hashlib.sha256(clip).hexdigest(),'boom_checksum':signatures.pop(),
        'wall_ns':ns,'median_ms':{k:round(statistics.median(v)/1e6,3) for k,v in ns.items()},
        'commands_per_second':{k:round(700e9/statistics.median(v),1) for k,v in ns.items()}},indent=2))


if __name__ == '__main__':
    main()
