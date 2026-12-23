"""Build a separate instrumented reference in a fresh directory, macOS only."""
from pathlib import Path
import argparse
import re
import shutil
import subprocess

from references import disable_wipe


HOOK = r'''
    if (players[0].mo && demoplayback) {
        extern int prndindex;
        mobj_t *m = players[0].mo;
        printf("TRACE %d %d %d %d %d %d %d %u %d %d %d %d\n",
               leveltime, m->x, m->y, m->z, m->momx, m->momy, m->momz,
               (unsigned)m->angle, players[0].health, prndindex, m->floorz,
               (int)players[0].readyweapon);
    }
'''


def build(source, output):
    if output.is_relative_to(source):
        raise ValueError('Keep output outside the source directory')
    output.mkdir(parents=True, exist_ok=False)
    g = output / 'reference'
    shutil.copytree(source, g, ignore=shutil.ignore_patterns('.git', 'build', '*.wad', '*.WAD'))
    disable_wipe(g/'d_main.c')
    tick = g/'p_tick.c'
    text = tick.read_text()
    marker = '    // for par times'
    if text.count(marker) != 1:
        raise ValueError('Expected exactly one post-tic hook in p_tick.c')
    tick.write_text(text.replace(marker, HOOK + marker))
    objs = re.search(r'SRC_DOOM = (.+)', (g/'Makefile.sdl').read_text())[1].split()
    if not objs or not all(re.fullmatch(r'[A-Za-z0-9_]+\.o', x) for x in objs):
        raise ValueError('Unexpected object name')
    files = [g/(x[:-2]+'.c') for x in objs if 'sdl' not in x and 'mus2mid' not in x]
    subprocess.run(['clang', '-O3', '-fwrapv', '-Wno-everything', '-include', 'stdio.h',
                    '-DDOOMGENERIC_RESX=320', '-DDOOMGENERIC_RESY=200', '-I', g, *files,
                    Path(__file__).with_name('null.c').resolve(), '-o', output/'oracle'], check=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('source', type=Path)
    ap.add_argument('output', type=Path)
    args = ap.parse_args()
    build(args.source.resolve(strict=True), args.output.resolve())
