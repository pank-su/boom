"""Build a separate Woof timedemo reference with per-frame validation."""
import argparse
from pathlib import Path
import os
import subprocess

REVISION = '40f9b4371acf50267f71d07aef137f6f617f2c3b'


def replace_once(path, before, after):
    text = path.read_text()
    if text.count(before) != 1:
        raise ValueError(f'Unexpected Woof source: {path.name}')
    path.write_text(text.replace(before, after))


def build(source, output):
    if output.is_relative_to(source):
        raise ValueError('Keep output outside the Woof checkout')
    if subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=source, text=True).strip() != REVISION:
        raise ValueError('Expected the pinned Woof revision')
    if subprocess.check_output(['git', 'status', '--porcelain'], cwd=source):
        raise ValueError('Use a clean checkout')
    output.mkdir(parents=True, exist_ok=False)
    tree = output/'source'
    # Export tracked sources only, never ignored build products or local config.
    subprocess.run(['git', 'checkout-index', '--all', '--prefix=' + str(tree) + os.sep],
                   cwd=source, check=True)
    main = tree/'src/d_main.c'
    game = tree/'src/g_game.c'
    wipe = 'if (gamestate != wipegamestate && !MP_WaitScreenActive())'
    replace_once(main, wipe, 'if (0 && gamestate != wipegamestate && !MP_WaitScreenActive())')
    marker = 'gamestate_t wipegamestate = GS_DEMOSCREEN;'
    header = Path(__file__).with_name('frame_window.h').read_text()
    replace_once(main, marker, marker + '\n' + header + 'unsigned boom_views = 0, boom_classic = 1;')
    draw = '        R_RenderPlayerView(&players[displayplayer]);\n    }\n\n    // clean up border stuff'
    replace_once(main, draw, draw.replace('\n    }', '\n        ++boom_views; count_view();\n        boom_classic &= video.width == 320 && video.height == 200;\n    }'))
    # Woof runs one tic before entering its display loop. Include that view
    # as well: otherwise 350 commands yield only 349 rendered views.
    start_loop = '    TryRunTics();\n\n    D_StartGameLoop();'
    replace_once(main, start_loop, start_loop + '\n    if (timingdemo && screenvisible) D_Display();')
    # Replace the end-of-demo GUI dialog, not the renderer or the timer.
    text = game.read_text()
    start = text.index('I_MessageBox("Timed %u gametics')
    end = text.index('I_SafeExit(0);', start)
    report = ('extern unsigned boom_views, boom_classic; extern void boom_report_window(unsigned); boom_report_window(boom_views);\n'
              '      fprintf(stderr, "\\nBOOM_WOOF %u %u %d %d %u %d\\n", (unsigned)gametic,\n'
              '              boom_views, video.width, video.height, boom_classic, players[displayplayer].health);\n'
              '      (void)realtics;\n      ')
    replace_once(game, text[start:end], report)
    out = output/'build'
    subprocess.run(['cmake', '-G', 'Ninja', '-S', tree, '-B', out,
                    '-DCMAKE_BUILD_TYPE=Release', '-DWITH_SNDFILE=OFF', '-DWITH_FLUIDSYNTH=OFF',
                    '-DWITH_XMP=OFF', '-DWITH_DISCORD_RPC=OFF'], check=True)
    subprocess.run(['cmake', '--build', out, '-j', '4'], check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    build(args.source.resolve(strict=True), args.output.resolve())