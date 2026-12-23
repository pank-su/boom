# Reproduce the eight-engine comparison

Use the current harness, not the one in the historical six-engine result. Follow the [Mac setup and pinned checkouts](six.md) through **All six with ThinLTO**, stopping immediately before `mkdir "$tmp/equal/results"`. Keep the same shell and the two pinned, immutable Freedoom 0.13.0 IWADs. Rebuild the controls with the new `frame_window.h`; old binaries cannot check the viewport. The native BOOM source is unchanged from `5ab7ab9`.

```sh
set -e
unset BLOOD_THREADS BLOOD_CC BLOOD_WASM_LD
git clone https://github.com/Daivuk/PureDOOM.git "$tmp/pure-src"
git -C "$tmp/pure-src" checkout --detach 355cfbd16fac119718879239336ee2ea408886bd
git clone https://github.com/jwhitham/HeadlessDoom.git "$tmp/headless-src"
git -C "$tmp/headless-src" checkout --detach 421905acebe3bd23246ceae755f0c2eb5cdc4602
root="$tmp/equal"
python3 -B bench/standalone.py pure "$tmp/pure-src" "$root/pure"
python3 -B bench/standalone.py headless "$tmp/headless-src" "$root/headless"
mkdir "$root/results"
for series in 1 2; do
  if [ "$series" = 1 ]; then
    set -- MAP03:350 E1M6:350 MAP22:350 MAP03:700
  else
    set -- MAP03:700 MAP22:350 E1M6:350 MAP03:350
  fi
  for fixture in "$@"; do
    map=${fixture%:*}; n=${fixture#*:}
    if [ "$map" = E1M6 ]; then wad=$WAD1; else wad=$WAD2; fi
    python3 -B bench/run.py --checked-classic --frame-window --immediate --level "$map" --commands "$n" \
      "$wad" ./boom "$root/classics/dg-nowipe" "$root/classics/choc-build/src/chocolate-doom" \
      --prboom "$root/prplus/build/prboom-plus" --dsda "$root/dsda/build/dsda-doom" \
      --woof "$root/woof/build/src/woof" --pure "$root/pure/pure" --headless "$root/headless/headless" \
      > "$root/results/$map-$n-$series.json"
  done
done
```

## What the adapters change

The controls are separate executables, never linked to BOOM. `standalone.py` checks the PureDOOM header and the sorted Headless Doom C/header inventory by content hash. It builds private copies with Apple Clang `-O3 -flto=thin -fwrapv`. Both controls skip wipes. PureDOOM returns from its single-frame loop, so the adapter returns after graphics initialization rather than falling through to the title screen. It calls `doom_force_update()` once per step with music and effects volume zero. Headless Doom uses its benchmark mode with a single IWAD and demo instead of the built-in playlist. Both check the demo marker, consumed command bytes, live player, view count and tic number. Audio playback and screen presentation are excluded; engine-specific bookkeeping remains.

All seven controls check the actual view after every `R_RenderPlayerView`, not just the framebuffer dimensions. With no explicit config, Chocolate Doom exited with `REJECT_VIEW 288 144` in a MAP03 probe. The runner now supplies `screenblocks 10` and high detail. BOOM uses its fixed 320-column view and 168 world rows, followed by the status bar. Its timer runs after joining workers and drawing the HUD. The controls sample immediately after the world view. Each interval includes the intervening game logic and rendering; the endpoints are not identical functions. This is not a pixel-equivalence test.

## Reading the data

Each series discards one warmup per executable, then rotates the starting engine over 24 rounds. The repeat reverses workload order. There are 1,536 timed process launches. For each input, compare binary, resource, IWAD and clip hashes, plus BOOM checksum, movement and health, before joining the two arrays per engine. Take the median of 48 raw nanosecond values, then divide by 1,000,000. Savings are `100 * (1 - median(BOOM) / median(PureDOOM))` before rounding. Count wins only when BOOM is strictly faster than all seven others in the same round. Use `view_ns` for the interval and `wall_ns` for the entire process. Do not pool different maps, command counts or binary versions.
