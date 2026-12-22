#!/bin/sh
set -eu
bin=${BOOM:-./boom}
wad=${1:?path to freedoom1.wad 0.13.0}
export SDL_VIDEO_DRIVER=dummy SDL_AUDIO_DRIVER=dummy
out=$("$bin" "$wad" E1M1 smoke)
printf '%s\n' "$out"
printf '%s\n' "$out" | grep -q 'sdl_frames=35'
printf '%s\n' "$out" | grep -q 'lines=1175 sectors=182'
printf '%s\n' "$out" | grep -q 'audio=1'
