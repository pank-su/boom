"""Build temporary copies of the two C baselines, never linked with BOOM. macOS."""
from pathlib import Path
import re
import shutil
import subprocess
import sys


def disable_wipe(path):
    src = path.read_text()
    cond = 'if (gamestate != wipegamestate)'
    if src.count(cond) != 1:
        raise ValueError('Expected exactly one screen wipe condition')
    path.write_text(src.replace(cond, 'if (0 && gamestate != wipegamestate)'))


def main(dg, choc, out):
    out.mkdir(parents=True, exist_ok=False)
    g = out/'dg-reference'
    c = out/'chocolate-src'
    shutil.copytree(dg, g, ignore=shutil.ignore_patterns('.git', 'build', '*.wad'))
    shutil.copytree(choc, c, ignore=shutil.ignore_patterns('.git', 'build', '*.wad'))
    disable_wipe(g/'d_main.c')
    disable_wipe(c/'src/doom/d_main.c')
    objs = re.search(r'SRC_DOOM = (.+)', (g/'Makefile.sdl').read_text())[1].split()
    files = [g/(x[:-2]+'.c') for x in objs if 'sdl' not in x and 'mus2mid' not in x]
    if not all(re.fullmatch(r'[A-Za-z0-9_]+\.o', x) for x in objs):
        raise ValueError('Unexpected object name')
    subprocess.run(['clang', '-O3', '-fwrapv', '-Wno-everything', '-DDOOMGENERIC_RESX=320',
                    '-DDOOMGENERIC_RESY=200', '-I', g, *files, Path(__file__).with_name('null.c'),
                    '-o', out/'dg-nowipe'], check=True)
    build = out/'choc-build'
    subprocess.run(['cmake', '-G', 'Ninja', '-S', c, '-B', build, '-DCMAKE_BUILD_TYPE=Release',
                    '-DCMAKE_POLICY_VERSION_MINIMUM=3.5', '-DENABLE_SDL2_MIXER=OFF',
                    '-DENABLE_SDL2_NET=OFF'], check=True)
    subprocess.run(['cmake', '--build', build, '--target', 'chocolate-doom', '-j', '4'], check=True)


if __name__ == '__main__':
    if len(sys.argv) != 4:
        raise SystemExit('references.py DOOMGENERIC_SOURCE_DIR CHOCOLATE_REPO NEW_BUILD_DIR')
    main(*(Path(p).resolve() for p in sys.argv[1:]))
