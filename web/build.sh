#!/bin/sh
# Build a separate, freestanding target without touching the native package.
set -eu
cd "$(dirname "$0")/.."
: "${BLOOD:=blood}"
: "${BLOOD_WASM_LD:=$(command -v wasm-ld)}"
export BLOOD_WASM_LD
work=$(mktemp -d "${TMPDIR:-/tmp}/boom-wasm.XXXXXX")
trap 'rm -rf "$work"' EXIT
for file in *.blood; do
    case "$file" in
        package.blood|main.blood|sdl.blood|demo.blood|checks.blood|*_test.blood) continue ;;
    esac
    cp "$file" "$work/"
done
cp web/package.blood.in "$work/package.blood"
cp web/browser.blood.in "$work/browser.blood"
(cd "$work" && "$BLOOD" build doomport --target wasm32-unknown-unknown --emit cdylib --release --opt 3 --all-errors -o core.wasm)
mkdir -p site
wasm-opt "$work/core.wasm" --all-features --asyncify --pass-arg=asyncify-imports@env.boom_frame -o site/boom.wasm
cp web/index.html web/mark.svg web/game.css web/engine.mjs web/game.mjs media/preview.png media/FREEDOOM-*.txt site/
cp LICENSE site/LICENSE.txt
python3 web/data.py "${1:?Pass the path to freedoom-0.13.0.zip}"
node web/check.mjs site
