"""Smoke-check a rendered start frame on every classic map marker in the supplied IWADs."""
import hashlib
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile


def check(binary, wad):
    b = wad.read_bytes()
    count, directory = struct.unpack_from('<II', b, 4)
    maps = []
    for i in range(count):
        name = struct.unpack_from('<8s', b, directory+16*i+8)[0].rstrip(b'\0')
        if re.fullmatch(rb'E[1-9]M[1-9]|MAP[0-9][0-9]', name):
            maps.append(name.decode())
    if not maps:
        raise ValueError('No classic maps')
    hashes = set()
    with tempfile.TemporaryDirectory(dir=os.getenv('TMPDIR')) as folder:
        for name in maps:
            f = Path(folder)/(name+'.raw')
            command = [binary, wad, name, 'shot', f]
            subprocess.run(command, stdout=subprocess.PIPE, check=True, timeout=35)
            data = f.read_bytes()
            if len(data) != 320*200*4 or len(set(data[:320*168*4])) < 5:
                raise ValueError('Bad frame: '+name)
            hashes.add(hashlib.sha256(data).hexdigest())
    print(wad.name, len(maps), 'frames,', len(hashes), 'different hashes')


if __name__ == '__main__':
    if len(sys.argv) < 3:
        raise SystemExit('check_maps.py BOOM IWAD [IWAD ...]')
    for path in sys.argv[2:]:
        check(Path(sys.argv[1]).resolve(), Path(path).resolve())
