"""Package only the two known, freely redistributable Freedoom 0.13.0 IWADs."""
import gzip
import hashlib
from pathlib import Path
import sys
from zipfile import ZipFile

HASHES = [
    '7323bcc168c5a45ff10749b339960e98314740a734c30d4b9f3337001f9e703d',
    'a8772e088847032510d97ba2312406a6998f21cbab44d4ff10696faa9c0ecd4b',
]


def package(archive, dest):
    if hashlib.sha256(archive.read_bytes()).hexdigest() != '3f9b264f3e3ce503b4fb7f6bdcb1f419d93c7b546f4df3e874dd878db9688f59':
        raise ValueError('Expected the original freedoom-0.13.0.zip')
    dest.mkdir(exist_ok=True)
    with ZipFile(archive) as z:
        for phase, digest in enumerate(HASHES, 1):
            data = z.read(f'freedoom-0.13.0/freedoom{phase}.wad')
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError('Unexpected IWAD')
            (dest/f'phase{phase}.gz').write_bytes(gzip.compress(data, compresslevel=6, mtime=0))


if __name__ == '__main__':
    package(Path(sys.argv[1]), Path('site'))
