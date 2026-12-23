#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${BLOOD:=blood}"
mkdir -p lib
source_lib="$(pkg-config --variable=libdir sdl3)/libSDL3.dylib"
if ! cmp -s "$source_lib" lib/libSDL3.dylib; then
    cp -L "$source_lib" lib/.sdl-$$
    mv -f lib/.sdl-$$ lib/libSDL3.dylib
fi
"$BLOOD" test
"$BLOOD" check
"$BLOOD" lint
"$BLOOD" build --release --opt 3 --lto thin -o boom
