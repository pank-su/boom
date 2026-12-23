#!/bin/sh
# Build a separate, freestanding target without touching the native package.
set -eu
cd "$(dirname "$0")/.."
: "${BLOOD:=blood}"
: "${BLOOD_WASM_LD:=$(command -v wasm-ld)}"
export BLOOD_WASM_LD
work=$(mktemp -d "${TMPDIR:-/tmp}/boom-wasm.XXXXXX")
trap 'rm -rf "$work"' EXIT
# Share the engine, but not the SDL entry point, filesystem saves or tests.
cp -R src/engine "$work/engine"
cp web/driver/package.blood web/driver/browser.blood "$work/"
(cd "$work" && "$BLOOD" build doomport --target wasm32-unknown-unknown --emit cdylib --release --opt 3 --all-errors -o core.wasm)
mkdir -p site
wasm-opt "$work/core.wasm" --all-features --asyncify --pass-arg=asyncify-imports@env.boom_frame -o site/boom.wasm
cp web/public/index.html web/public/mark.svg web/public/game.css web/public/engine.mjs web/public/game.mjs site/
cp media/preview.png media/FREEDOOM-*.txt site/
cp LICENSE site/LICENSE.txt
python3 web/data.py "${1:?Pass the path to freedoom-0.13.0.zip}"
node web/check.mjs site
