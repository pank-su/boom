"""Build independent timedemo controls in new directories, macOS Apple Clang."""
from pathlib import Path
import hashlib
import subprocess
import sys

FLAGS = ['clang', '-std=gnu11', '-O3', '-flto=thin', '-fwrapv', '-Wno-everything']
PURE = 'ec16ce721436bf3fa4c338320afedd56a93c0b563a94ebf283718503c71ca780'
HEADLESS = '971088f4c7ec0de5a303d7d0123c3f0a5750b7958b5ecb65692c0267e69d4033'
TIMER = Path(__file__).with_name('frame_window.h').read_text() + """
unsigned timed_views, valid_views = 1;
"""


def change(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'Unexpected source around {old}')
    return text.replace(old, new)


def display(text, call):
    text = change(text, 'if (gamestate != wipegamestate)', 'if (0 && gamestate != wipegamestate)')
    return TIMER + change(text, call, '{ ' + call + """
        count_view(); ++timed_views;
        valid_views &= gametic == timed_views && demoplayback && !automapactive &&
            viewwidth == 320 && viewheight == 168 && players[displayplayer].health > 0;
    }""")


def finish(text, line, tag):
    report = r"""{
        extern unsigned timed_views, valid_views;
        extern void boom_report_window(unsigned);
        if (!demoplayback || *demo_p != DEMOMARKER || demo_p-demobuffer != 13+4*gametic ||
            !valid_views || timed_views != gametic || (gametic != 350 && gametic != 700)) exit(8);
        boom_report_window(timed_views);
        fprintf(stderr, "\nBOOM_TAG %u %u %d %d %u %d\n", (unsigned)gametic, timed_views,
                SCREENWIDTH, SCREENHEIGHT, valid_views, players[displayplayer].health);
        exit(0);
    }
    """.replace('BOOM_TAG', 'BOOM_' + tag)
    return change(text, line, report + line)


def pure(src, out):
    raw = (src/'PureDOOM.h').read_bytes()
    if hashlib.sha256(raw).hexdigest() != PURE:
        raise ValueError('Expected PureDOOM 355cfbd16fac119718879239336ee2ea408886bd')
    text = display(raw.decode(), 'R_RenderPlayerView(&players[displayplayer]);')
    # This port returns from D_DoomLoop after one frame, so the upstream
    # timedemo branch would otherwise continue on to D_StartTitle.
    text = change(text, 'G_TimeDemo(myargv[p + 1]);\n        D_DoomLoop();  // never returns',
                  'G_TimeDemo(myargv[p + 1]);\n        I_InitGraphics(); return;')
    text = finish(text, '//I_Error("Error: timed %i gametics', 'PURE')
    (out/'PureDOOM.h').write_text(text)
    (out/'main.c').write_text('''#include <stdlib.h>
#define DOOM_IMPLEMENT_PRINT
#define DOOM_IMPLEMENT_MALLOC
#define DOOM_IMPLEMENT_FILE_IO
#define DOOM_IMPLEMENT_GETTIME
#define DOOM_IMPLEMENT_EXIT
#define DOOM_IMPLEMENT_GETENV
#define DOOM_IMPLEMENTATION
#include "PureDOOM.h"
int main(int argc, char **argv) {
    doom_set_default_int("screenblocks", 10);
    doom_set_default_int("music_volume", 0);
    doom_set_default_int("sfx_volume", 0);
    doom_init(argc, argv, 0);
    for(int i=0;i<701;i++) doom_force_update();
    return 7;
}
''')
    subprocess.run([*FLAGS, 'main.c', '-o', 'pure'], cwd=out, check=True)


def headless(src, out):
    root = src/'headless_doom'
    data = {p.name: p.read_bytes() for p in root.iterdir() if p.suffix in ('.h','.c')}
    h = hashlib.sha256()
    for name in sorted(data):
        h.update(name.encode() + b'\0' + hashlib.sha256(data[name]).digest())
    if h.hexdigest() != HEADLESS:
        raise ValueError('Expected Headless Doom 421905acebe3bd23246ceae755f0c2eb5cdc4602')
    for name, raw in data.items():
        (out/name).write_bytes(raw)
    # HEADLESS normally ignores all arguments. Only expose the three switches
    # the fixed harness needs; the stock benchmark uses a built-in playlist.
    args = out/'m_argv.c'
    args.write_text(change(args.read_text(),
        '#ifndef HEADLESS // DSB-12 - headless mode does not use any command-line parameters',
        '#if 1\n    if (strcmp(check,"-iwad") && strcmp(check,"-timedemo") && strcmp(check,"-noblit")) return 0;'))
    # Select one pinned Freedoom file instead of the four upstream DDQ demos.
    harness = (out/'headless.c').read_text()
    start = harness.index('    gamemode = retail;')
    end = harness.index('    singletics = true;', start)
    harness = change(harness, harness[start:end], '''    int iw = M_CheckParm("-iwad");
    if (!iw || iw+1 >= myargc) exit(9);
    if (!strcmp(myargv[iw+1], "doom2.wad")) gamemode = commercial;
    else if (!strcmp(myargv[iw+1], "doomu.wad")) gamemode = retail;
    else exit(10);
    D_AddFile(myargv[iw+1]);
''')
    # Its M_Init already calls M_SizeDisplay(1), advancing from 9 to 10.
    (out/'headless.c').write_text(harness)
    main = out/'d_main.c'
    main.write_text(display(main.read_text(), 'R_RenderPlayerView (&players[displayplayer]);'))
    game = out/'g_game.c'
    text = finish(game.read_text(), 'I_Error ("timed %i gametics', 'HEADLESS')
    game.write_text('#include <stdlib.h>\n#include <stdio.h>\n'+text)
    files = sorted(n for n in data if n.endswith('.c'))
    subprocess.run([*FLAGS, '-DHEADLESS', *files, '-o', 'headless'], cwd=out, check=True)


if __name__ == '__main__':
    method, repo, target = sys.argv[1:]
    path = Path(target).resolve()
    path.mkdir(parents=True, exist_ok=False)
    {'pure':pure, 'headless':headless}[method](Path(repo).resolve(), path)
