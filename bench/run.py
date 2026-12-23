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


FIXTURES = {
    'E1M6': '7323bcc168c5a45ff10749b339960e98314740a734c30d4b9f3337001f9e703d',
    'MAP03': 'a8772e088847032510d97ba2312406a6998f21cbab44d4ff10696faa9c0ecd4b',
    'MAP22': 'a8772e088847032510d97ba2312406a6998f21cbab44d4ff10696faa9c0ecd4b',
}


DEMOS = {'E1M6': (b'DEMO1', 2, 1, 6), 'MAP03': (b'DEMO1', 2, 1, 3), 'MAP22': (b'DEMO3', 3, 1, 22)}
CONTROL_TAGS = {'Woof': 'BOOM_WOOF', 'PrBoom+': 'BOOM_PRPLUS', 'DSDA-Doom': 'BOOM_DSDA',
                'PureDOOM': 'BOOM_PURE', 'Headless Doom': 'BOOM_HEADLESS'}


def demo_prefix(data, length, level):
    if length not in (350, 700) or level not in DEMOS:
        raise ValueError('Unsupported demo fixture')
    _, skill, episode, map_id = DEMOS[level]
    header = bytes([109, skill, episode, map_id, 0, 0, 0, 0, 0, 1, 0, 0, 0])
    end = 13+length*4
    if len(data) <= end or data[:13] != header or 128 in data[13:end:4]:
        raise ValueError('Short, early-terminated or incompatible demo')
    return data[:end] + bytes([128])


def take_clip(wad, length=700, level='E1M6'):
    if length not in (350, 700):
        raise ValueError('Expected 350 or 700 commands')
    b = wad.read_bytes()
    if level not in FIXTURES or hashlib.sha256(b).hexdigest() != FIXTURES[level]:
        raise ValueError(f'Expected the pinned Freedoom 0.13.0 IWAD for {level}')
    count, table = struct.unpack_from('<II', b, 4)
    for i in reversed(range(count)):
        pos, size, name = struct.unpack_from('<II8s', b, table+16*i)
        if name.rstrip(b'\0') == DEMOS[level][0]:
            return demo_prefix(b[pos:pos+size], length, level)
    raise ValueError('Missing demo')


CLASSIC_TAGS = {'doomgeneric': 'BOOM_DG', 'Chocolate Doom': 'BOOM_CHOC'}


def signature(name, code, log, length, immediate=False, checked_classic=False):
    if name == 'BOOM':
        markers = [line for line in log.splitlines() if line.startswith('immediate_frames=')]
        if markers != ([f'immediate_frames={length}'] if immediate else []):
            raise RuntimeError(f'Unexpected per-frame completion: {markers}')
        lines = [line for line in log.splitlines() if line.startswith('frames=')]
        pattern = (rf'frames={length} ns=[0-9]+ checksum=([0-9]+) moving=([0-9]+) '
                   rf'simulated={length} kills=[0-9]+ hp=([0-9]+)(?: secrets=[0-9]+)?')
        match = re.fullmatch(pattern, lines[0]) if len(lines) == 1 else None
        if code or not match or not 0 < int(match[2]) <= length or not int(match[3]):
            raise RuntimeError(log[-450:])
        return match[1], int(match[2]), int(match[3])
    if name in CONTROL_TAGS or (checked_classic and name in CLASSIC_TAGS):
        tag = CONTROL_TAGS.get(name) or CLASSIC_TAGS[name]
        rows = [s for s in log.splitlines() if s.startswith('BOOM_')]
        expected = rf'{tag} {length} {length} 320 200 1 [1-9][0-9]*'
        if len(rows) != 1 or not re.fullmatch(expected, rows[0]):
            raise RuntimeError(log[-450:])
        if name in CONTROL_TAGS:
            if code:
                raise RuntimeError(log[-450:])
            return None
    timed = re.findall(r'\btimed ([0-9]+) gametics in [0-9]+ realtics\b', log)
    if code not in (0, 255) or timed != [str(length)]:
        raise RuntimeError(log[-450:])
    return None


def frame_window(log, length):
    rows = [s for s in log.splitlines() if s.startswith('FRAME_WINDOW')]
    valid = re.fullmatch(rf'FRAME_WINDOW {length} {length-1} ([1-9][0-9]*)', rows[0]) if len(rows) == 1 else None
    if length <= 1 or not valid:
        raise RuntimeError(f'Invalid frame window: {rows}')
    return int(valid[1])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--commands', choices=(350, 700), default=350, type=int)
    ap.add_argument('--frame-window', action='store_true', help='measure first through last view, immediate mode only')
    ap.add_argument('--checked-classic', action='store_true', help='require references.py --count-views')
    ap.add_argument('--prboom', type=Path, help='PrBoom+ build from bench/boom_family.py')
    ap.add_argument('--dsda', type=Path, help='DSDA-Doom build from bench/boom_family.py')
    ap.add_argument('--pure', type=Path, help='instrumented PureDOOM')
    ap.add_argument('--headless', type=Path, help='instrumented Headless Doom')
    ap.add_argument('--woof', type=Path, help='validated Woof build from bench/woof.py')
    ap.add_argument('--immediate', action='store_true', help='join the SDL renderer after each tic, without presentation')
    ap.add_argument('--level', choices=tuple(FIXTURES), default='E1M6')
    for param in ['wad', 'boom', 'doomgeneric', 'chocolate']:
        ap.add_argument(param, type=Path)
    args = ap.parse_args()
    if args.frame_window and not (args.immediate and args.checked_classic):
        ap.error('--frame-window needs --immediate and --checked-classic')
    wad = args.wad.resolve()
    length = args.commands
    clip = take_clip(wad, length, args.level)
    common = ['-iwad', str(wad), '-timedemo', 'clip', '-nosound', '-nogui', '-noblit', '-window']
    switches = [*common, '-nomouse']
    mode = 'immediate' if args.immediate else 'timedemo'
    commands = {'BOOM': [args.boom.resolve(), wad, args.level, mode, 'clip.lmp'],
                'doomgeneric': [args.doomgeneric.resolve(), *switches],
                'Chocolate Doom': [args.chocolate.resolve(), *switches, '-config', 'classic.cfg']}
    if args.woof:
        commands['Woof'] = [args.woof.resolve(strict=True), *common,
                            '-noautoload', '-nouncapped', '-config', 'classic.cfg']
    data_files = {}
    for key, path, filename in [('PrBoom+', args.prboom, 'prboom-plus.wad'),
                                ('DSDA-Doom', args.dsda, 'dsda-doom.wad')]:
        if path is None:
            continue
        binary = path.resolve(strict=True)
        data_files[key] = binary.with_name(filename).resolve(strict=True)
        commands[key] = [binary, '-iwad', str(wad), '-timedemo', 'clip', '-nosound',
                         '-window', '-nomouse', '-geom', '320x200', '-config', 'classic.cfg']
        if key == 'DSDA-Doom':
            commands[key].append('-noautoload')
    if args.pure:
        commands['PureDOOM'] = [args.pure.resolve(strict=True), '-timedemo', 'clip', '-noblit']
    if args.headless:
        commands['Headless Doom'] = [args.headless.resolve(strict=True), 'benchmark',
                                     '-timedemo', 'clip', '-noblit', '-iwad',
                                     'doomu.wad' if args.level == 'E1M6' else 'doom2.wad']
    runs = 3*len(commands)  # Rotate through all starting positions three times.
    ns = {name: [] for name in commands}
    frame_times = {name: [] for name in commands}
    signatures = set()
    loop_ns = []
    tags = dict(CONTROL_TAGS)
    if args.checked_classic:
        tags.update(CLASSIC_TAGS)
    reports = {k: [] for k in commands if k in tags}
    names = list(commands)
    with tempfile.TemporaryDirectory() as d:
        for name in names:
            root = Path(d)/name
            root.mkdir()
            (root/'clip.lmp').write_bytes(clip)
            if name in ('PureDOOM', 'Headless Doom'):
                (root/('doomu.wad' if args.level == 'E1M6' else 'doom2.wad')).symlink_to(wad)
            if name in data_files:
                asset = data_files[name]
                (root/asset.name).symlink_to(asset)
            if name == 'DSDA-Doom':
                (root/'Library/Application Support/dsda-doom/dsda_doom_data'/wad.stem).mkdir(parents=True)
        for iteration in range(runs+1):
            for name in names:
                home = Path(d)/name
                if name == 'Chocolate Doom':
                    (home/'classic.cfg').write_text('screenblocks 10\ndetaillevel 0\n')
                if name == 'Woof':
                    (home/'classic.cfg').write_text(
                        'current_video_height 200\ncorrect_pixel_ratio 1\naspect_ratio 1\n'
                        'fullscreen 0\nuse_vsync 0\nframerate_limit 35\nframerate_target 0\nscreenblocks 10\n')
                if name in data_files:
                    renderer = 'Software' if name == 'DSDA-Doom' else '8bit'
                    (home/'classic.cfg').write_text(
                        'screen_resolution "320x200"\nuse_fullscreen 0\nuncapped_framerate 0\n'
                        f'screenblocks 10\nvideomode "{renderer}"\n')
                env = dict(os.environ, HOME=str(home), XDG_CONFIG_HOME=str(home),
                           XDG_DATA_HOME=str(home), SDL_VIDEODRIVER='dummy',
                           SDL_AUDIODRIVER='dummy', SDL_RENDER_DRIVER='software')
                if name in ('PureDOOM', 'Headless Doom'):
                    env.update(HOME='.', DOOMWADDIR='.')
                if name == 'Woof':
                    env.update(SDL_VIDEO_DRIVER='dummy', SDL_AUDIO_DRIVER='dummy')
                start = time.perf_counter_ns()
                p = subprocess.run(commands[name], cwd=home, env=env, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, timeout=60)
                elapsed = time.perf_counter_ns()-start
                log = p.stdout.decode(errors='replace')
                result = signature(name, p.returncode, log, length, args.immediate, args.checked_classic)
                if args.frame_window:
                    window_ns = frame_window(log, length)
                    if window_ns > elapsed:
                        raise RuntimeError('Frame window exceeds process wall time')
                    if iteration:
                        frame_times[name].append(window_ns)
                if name in reports and iteration:
                    reports[name].append(next(s for s in log.splitlines() if s.startswith(tags[name])))
                if result is not None:
                    signatures.add(result)
                    if iteration:
                        loop_ns.append(int(re.search(r'^frames=[0-9]+ ns=([0-9]+) ', log, re.M)[1]))
                if iteration:
                    ns[name].append(elapsed)
            names = names[1:]+names[:1]
    if len(signatures) != 1:
        raise RuntimeError('Unstable BOOM checksum')
    checksum, moving, health = signatures.pop()
    print(json.dumps({'level':args.level,'boom_mode':mode,'wad_sha256':FIXTURES[args.level],
        'commands':length,'warmups':1,'runs':runs,
        'metric':'process wall clock, including startup and shutdown; no screen wipe',
        'clip_sha256':hashlib.sha256(clip).hexdigest(),'boom_checksum':checksum,
        'boom_moving':moving, 'boom_hp':health,
        'binary_sha256':{k:hashlib.sha256(v[0].read_bytes()).hexdigest() for k,v in commands.items()},
        'boom_loop_ns':loop_ns,'woof_reports':reports.get('Woof', []),
        'reference_reports':reports,'demo':DEMOS[args.level][0].decode('ascii'),
        'resource_sha256':{k:hashlib.sha256(v.read_bytes()).hexdigest() for k,v in data_files.items()},
        'view_interval_count':length-1 if args.frame_window else None,
        'view_ns':frame_times if args.frame_window else None,
        'wall_ns':ns,'median_ms':{k:round(statistics.median(v)/1e6,3) for k,v in ns.items()},
        'commands_per_second':{k:round(length*1e9/statistics.median(v),1) for k,v in ns.items()}},indent=2))


if __name__ == '__main__':
    main()
