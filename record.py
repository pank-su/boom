"""Capture the game's actual 35 Hz framebuffer and DMX events, without overlays."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import tempfile
import wave


def capture(game, wad, output):
    with tempfile.TemporaryDirectory(dir=os.getenv('TMPDIR')) as tmp:
        folder = Path(tmp)
        log = subprocess.check_output([game, wad, 'E1M1', 'record', folder], text=True, timeout=180)
        frames = int(re.search(r'frames=(\d+)', log)[1])
        print(log.strip().splitlines()[-1])
        if any((folder / f'{i}.raw').stat().st_size != 256000 for i in range(frames)):
            raise ValueError('Incomplete video frame')
        pcm = (folder/'audio.u8').read_bytes()
        if len(pcm) != frames*630:
            raise ValueError('Incomplete mixer output')
        wav = folder / 'sound.wav'
        with wave.open(str(wav), 'wb') as audio:
            audio.setparams((1, 1, 22050, 0, 'NONE', ''))
            audio.writeframes(pcm)
        subprocess.run(['ffmpeg', '-v', 'error', '-xerror', '-y', '-f', 'image2', '-framerate', '35',
                        '-c:v', 'rawvideo', '-pixel_format', 'bgr0', '-video_size', '320x200', '-i',
                        folder/'%d.raw', '-i', wav, '-vf', 'scale=960:720:flags=neighbor,setsar=1',
                        '-c:v', 'libx264', '-crf', '17', '-pix_fmt', 'yuv420p', '-c:a', 'aac',
                        '-b:a', '96k', '-movflags', '+faststart', output], check=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('game', type=Path)
    ap.add_argument('wad', type=Path)
    ap.add_argument('output', type=Path)
    args = ap.parse_args()
    capture(args.game.resolve(), args.wad.resolve(), args.output)
