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
        player_t *p = &players[0];
        pspdef_t *gun = &p->psprites[ps_weapon], *flash = &p->psprites[ps_flash];
        printf("WEAP %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d\n",
               leveltime, (int)p->readyweapon+1,
               p->pendingweapon == wp_nochange ? 0 : (int)p->pendingweapon+1,
               gun->state ? (int)(gun->state-states) : 0, gun->tics, gun->sx, gun->sy,
               flash->state ? (int)(flash->state-states) : 0, flash->tics,
               p->extralight, p->refire, !!p->attackdown,
               p->ammo[am_clip], p->ammo[am_shell], p->ammo[am_cell], p->ammo[am_misl]);
    }
'''


START = r'''
    if (getenv("BOOM_COMPARE_START")) {
        extern int prndindex;
        extern void P_MobjThinker(mobj_t *);
        if (getenv("BOOM_COMPARE_IDLE")) {
            ticcmd_t cmd = {0};
            players[0].cmd = cmd;
            P_Ticker();
            if (leveltime != 1) _Exit(3);
        }
        int count = 0;
        for (thinker_t *t = thinkercap.next; t != &thinkercap; t = t->next) {
            if (t->function.acp1 != (actionf_p1) P_MobjThinker) continue;
            mobj_t *a = (mobj_t *)t;
            printf("\nACT %d %d %d %d %u %d %d %d %d %d %d %d\n",
                   a->player ? 1 : a->info->doomednum, a->x, a->y, a->z,
                   (unsigned)a->angle, a->floorz, a->ceilingz, a->lastlook,
                   a->tics, a->reactiontime, !!(a->flags & MF_AMBUSH), a->health);
            ++count;
        }
        for (int id = 0; id < numsectors; ++id) {
            sector_t *s = &sectors[id];
            printf("SEC %d %d %d %d %d\n", id, s->floorheight,
                   s->ceilingheight, s->lightlevel, s->special);
        }
        printf("START %d %d %d %d %d %d\n",count,numsectors,prndindex,
               totalkills,totalitems,totalsecret);
        fflush(stdout);
        _Exit(0);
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
    setup = g/'p_setup.c'
    text = setup.read_text()
    marker = '    P_SpawnSpecials ();'
    if text.count(marker) != 1:
        raise ValueError('Expected exactly one startup hook in p_setup.c')
    setup.write_text('#include <stdlib.h>\n' + text.replace(marker, marker + START))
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
