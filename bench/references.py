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


def count_views(root, tag):
    main = root/'d_main.c'
    game = root/'g_game.c'
    text = main.read_text()
    render = 'R_RenderPlayerView (&players[displayplayer]);'
    start = 'D_StartGameLoop();'
    if text.count(render) != 1 or text.count(start) != 1:
        raise ValueError('Unexpected classic display loop')
    # TryRunTics precedes the normal display loop in both ports. Draw that
    # first tic after graphics initialization, without consuming another.
    text = text.replace(start, start+'\n    if (M_CheckParm("-timedemo")) D_Display();')
    text = text.replace(render, '{ '+render+' ++boom_views; count_view(); '
                        'boom_classic &= SCREENWIDTH == 320 && SCREENHEIGHT == 200; }')
    main.write_text(Path(__file__).with_name('frame_window.h').read_text() + 'unsigned boom_views = 0, boom_classic = 1;\n'+text)
    text = game.read_text()
    end = 'I_Error ("timed %i gametics in %i realtics (%f fps)",'
    if text.count(end) != 1:
        raise ValueError('Unexpected classic completion protocol')
    report = ('{ extern unsigned boom_views, boom_classic; extern void boom_report_window(unsigned); boom_report_window(boom_views);\n'
              f'fprintf(stderr, "\\nBOOM_{tag} %u %u %d %d %u %d\\n", (unsigned)gametic,\n'
              '        boom_views, SCREENWIDTH, SCREENHEIGHT, boom_classic, players[displayplayer].health); }\n')
    game.write_text('#include <stdio.h>\n'+text.replace(end, report+end))


def main(dg, choc, out, checked=False):
    out.mkdir(parents=True, exist_ok=False)
    g = out/'dg-reference'
    c = out/'chocolate-src'
    shutil.copytree(dg, g, ignore=shutil.ignore_patterns('.git', 'build', '*.wad'))
    shutil.copytree(choc, c, ignore=shutil.ignore_patterns('.git', 'build', '*.wad'))
    disable_wipe(g/'d_main.c')
    disable_wipe(c/'src/doom/d_main.c')
    if checked:
        count_views(g, 'DG')
        count_views(c/'src/doom', 'CHOC')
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
    checked = sys.argv[1:2] == ['--count-views']
    paths = sys.argv[2:] if checked else sys.argv[1:]
    if len(paths) != 3:
        raise SystemExit('references.py [--count-views] DOOMGENERIC_SOURCE_DIR CHOCOLATE_REPO NEW_BUILD_DIR')
    main(*(Path(p).resolve() for p in paths), checked=checked)