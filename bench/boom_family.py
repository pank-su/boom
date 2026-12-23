"""Build pinned, standalone PrBoom+ and DSDA-Doom software-renderer controls."""
import argparse
import os
from pathlib import Path
import subprocess

from woof import replace_once

REVISIONS = {
    'prboom-plus': '969515162c5aebea4ad7a125ee178dcad3d576ad',
    'dsda-doom': '5a2f7208b4d69fae3f8f228c5c892569328f2ff5',
}


def build(name, source, output):
    if output.is_relative_to(source):
        raise ValueError('Keep build outside the source checkout')
    if subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=source, text=True).strip() != REVISIONS[name]:
        raise ValueError('Wrong source revision')
    if subprocess.check_output(['git', 'status', '--porcelain'], cwd=source):
        raise ValueError('Use a clean checkout')
    output.mkdir(parents=True, exist_ok=False)
    sources = output/'source'
    subprocess.run(['git', 'checkout-index', '--all', '--prefix=' + str(sources) + os.sep],
                   cwd=source, check=True)
    tree = sources/'prboom2'
    main = tree/'src/d_main.c'
    game = tree/'src/g_game.c'
    video = tree/'src/SDL/i_video.c'
    dsda = name == 'dsda-doom'
    tag = 'DSDA' if dsda else 'PRPLUS'
    marker = 'gamestate_t    wipegamestate = GS_DEMOSCREEN;'
    header = Path(__file__).with_name('frame_window.h').read_text()
    replace_once(main, marker, marker + '\n' + header + 'unsigned boom_views = 0, boom_classic = 1;')
    replace_once(main, 'if ((wipe = (gamestate != wipegamestate)))', 'if ((wipe = 0))')
    # Only skip presentation, not drawing the world, actors or HUD.
    flip = 'void I_FinishUpdate (void)\n{'
    replace_once(video, flip, flip + '\n  return;')
    draw = 'R_RenderPlayerView' + ('' if dsda else ' ') + '(&players[displayplayer]);'
    replace_once(main, draw, draw + '\n      ++boom_views; count_view();\n      boom_classic &= SCREENWIDTH == 320 && SCREENHEIGHT == 200;')
    # Keep the save-defaults call, replace the final timedemo dialog/log.
    text = game.read_text()
    start = text.index(('lprintf(LO_INFO, ' if dsda else 'I_Error (') + '"Timed %u gametics')
    end = text.index('TICRATE / realtics);', start) + len('TICRATE / realtics);')
    report = ('extern unsigned boom_views, boom_classic; extern void boom_report_window(unsigned); boom_report_window(boom_views);\n'
              f'      fprintf(stderr, "\\nBOOM_{tag} %u %u %d %d %u %d\\n", (unsigned)gametic,\n'
              '              boom_views, SCREENWIDTH, SCREENHEIGHT, boom_classic, players[displayplayer].health);\n'
              '      (void)realtics;\n      I_SafeExit(0);')
    replace_once(game, text[start:end], report)
    out = output/'build'
    extra = (['-DWITH_XMP=OFF', '-DENABLE_PACKAGING=OFF'] if dsda else
             ['-DBUILD_GL=OFF', '-DWITH_MIXER=OFF', '-DWITH_NET=OFF', '-DWITH_PCRE=OFF'])
    subprocess.run(['cmake', '-G', 'Ninja', '-S', tree, '-B', out,
                    '-DCMAKE_BUILD_TYPE=Release', '-DCMAKE_POLICY_VERSION_MINIMUM=3.5',
                    '-DWITH_IMAGE=OFF', '-DWITH_FLUIDSYNTH=OFF', *extra], check=True)
    subprocess.run(['cmake', '--build', out, '--target', name, '-j', '4'], check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('name', choices=REVISIONS)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    build(args.name, args.source.resolve(strict=True), args.output.resolve())