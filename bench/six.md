# Reproduce the six-engine comparison

For the [eight-engine comparison](eight.md), use the current scripts and the build steps below. For the historical six-engine texture results only, use the scripts at `5ab7ab9`: their framebuffer check did not catch a smaller default game view in Chocolate Doom. Current scripts explicitly select and validate the full 320×168 game view.

Use an Apple Silicon Mac with Command Line Tools, CMake, Ninja, pkg-config, SDL2-compat, SDL3, Python 3 and Blood 0.0.19 on PATH. The results used Apple Clang 17, CMake 4.5.1 and SDL3 3.4.14. Run the sections in order in one shell from the BOOM repository root. Set `WAD1` and `WAD2` to the two trusted, extracted Freedoom 0.13.0 IWAD files. Do not modify the memory-mapped inputs while a run is in progress. No commercial data is required.

## Classic controls and Woof

Only use trusted source checkouts. The scripts build reference programs in separate directories and do not link any reference engine to BOOM. `--count-views` enables the startup display correction for the classic controls. The original, uncorrected 349-view runs were not included.

```sh
set -e
: "${WAD1:?Set WAD1}" "${WAD2:?Set WAD2}"
unset BLOOD_THREADS BLOOD_CC BLOOD_WASM_LD
sh build.sh
python3 -B -m unittest discover -s bench -p 'test_*.py'
tmp=$(mktemp -d)
git clone https://github.com/ozkl/doomgeneric.git "$tmp/dg"
git -C "$tmp/dg" checkout --detach e257a09527062bfb986b6e5e0780839b6cbd5b71
git clone https://github.com/chocolate-doom/chocolate-doom.git "$tmp/choc"
git -C "$tmp/choc" checkout --detach 410d96855b5df5410ff591a90efeafa889119224
python3 bench/references.py --count-views "$tmp/dg/doomgeneric" "$tmp/choc" "$tmp/checked"
git clone https://github.com/libsdl-org/SDL_net.git "$tmp/net"
git -C "$tmp/net" checkout --detach 1a84a2a6b9663572f77e2eb5348d42845bac0053
cmake -G Ninja -S "$tmp/net" -B "$tmp/net-build" -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$tmp/deps" -DSDLNET_SAMPLES=OFF
cmake --build "$tmp/net-build" --target install -j 4
git clone https://github.com/kcat/openal-soft.git "$tmp/al"
git -C "$tmp/al" checkout --detach dc7d7054a5b4f3bec1dc23a42fd616a0847af948
cmake -G Ninja -S "$tmp/al" -B "$tmp/al-build" -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$tmp/deps" -DALSOFT_EXAMPLES=OFF -DALSOFT_UTILS=OFF -DALSOFT_NO_CONFIG_UTIL=ON
cmake --build "$tmp/al-build" --target install -j 4
git clone https://github.com/fabiangreffrath/woof.git "$tmp/woof"
git -C "$tmp/woof" checkout --detach 40f9b4371acf50267f71d07aef137f6f617f2c3b
CMAKE_PREFIX_PATH="$tmp/deps" python3 bench/woof.py "$tmp/woof" "$tmp/woof-ref"
```

## PrBoom+ and DSDA-Doom

The game targets do not require the separate legacy PrBoom+ Mac launcher. Keep each engine’s generated resource WAD beside its binary. Only runtime data and binaries in the temporary directory are used for these controls. DSDA-Doom needs SDL2_mixer, libsndfile and libzip even when sound is disabled. Install those into a private prefix as follows.

```sh
prefix="$tmp/ds-deps"
component() {
  name=$1; repo=$2; rev=$3; shift 3
  git clone "$repo" "$tmp/$name"
  git -C "$tmp/$name" checkout --detach "$rev"
  cmake -G Ninja -S "$tmp/$name" -B "$tmp/$name-build" -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_POLICY_VERSION_MINIMUM=3.5 -DCMAKE_INSTALL_PREFIX="$prefix" "$@"
  cmake --build "$tmp/$name-build" --target install -j 4
}
component mix https://github.com/libsdl-org/SDL_mixer.git 171eb2d420d5643e4ee11514a06e04a41a463bbd \
  -DSDL2MIXER_SAMPLES=OFF -DSDL2MIXER_FLAC=OFF -DSDL2MIXER_MOD=OFF -DSDL2MIXER_MP3=OFF \
  -DSDL2MIXER_MIDI=OFF -DSDL2MIXER_OPUS=OFF -DSDL2MIXER_VORBIS=OFF -DSDL2MIXER_WAVPACK=OFF
component snd https://github.com/libsndfile/libsndfile.git 72f6af15e8f85157bd622ed45b979025828b7001 \
  -DBUILD_PROGRAMS=OFF -DBUILD_EXAMPLES=OFF -DBUILD_TESTING=OFF -DBUILD_SHARED_LIBS=ON \
  -DENABLE_EXTERNAL_LIBS=OFF -DENABLE_MPEG=OFF
component zip https://github.com/nih-at/libzip.git f30f5290de485348442d168cd7b2eb714d1f20f9 \
  -DBUILD_TOOLS=OFF -DBUILD_EXAMPLES=OFF -DBUILD_REGRESS=OFF -DBUILD_DOC=OFF -DBUILD_SHARED_LIBS=ON \
  -DENABLE_GNUTLS=OFF -DENABLE_MBEDTLS=OFF -DENABLE_OPENSSL=OFF

git clone https://github.com/coelckers/prboom-plus.git "$tmp/prplus"
git -C "$tmp/prplus" checkout --detach 969515162c5aebea4ad7a125ee178dcad3d576ad
python3 bench/boom_family.py prboom-plus "$tmp/prplus" "$tmp/pr-ref"
git clone https://github.com/kraflab/dsda-doom.git "$tmp/dsda"
git -C "$tmp/dsda" checkout --detach 5a2f7208b4d69fae3f8f228c5c892569328f2ff5
CMAKE_PREFIX_PATH="$prefix" python3 bench/boom_family.py dsda-doom "$tmp/dsda" "$tmp/ds-ref"
```

## All six with ThinLTO

For [guarded texture stepping](results/m1-pro-texstep.json) and [the preceding comparison](results/m1-pro-visibility.json), use `sh build.sh` for BOOM. Follow the dependency and checkout steps above, then run this block in the same shell after all paths exist. These additional builds go to new directories. The classic script calls Clang directly for doomgeneric, so the temporary copy below adds the explicit compiler argument; environment flags alone would not change it. The CMake programs use the same release options as before plus `-flto=thin` at compile and link time. Platform libraries are not rebuilt with these settings.

```sh
mkdir "$tmp/equal"
cp bench/null.c bench/frame_window.h "$tmp/equal/"
python3 - "$tmp/equal/thin_classic.py" <<'PY'
import sys
from pathlib import Path
src = Path('bench/references.py').read_text()
old = "['clang', '-O3',"
if src.count(old) != 1:
    raise SystemExit('Unexpected compiler invocation')
Path(sys.argv[1]).write_text(src.replace(old, "['clang', '-flto=thin', '-O3',"))
PY
(
  export CFLAGS=-flto=thin CXXFLAGS=-flto=thin LDFLAGS=-flto=thin
  python3 -B "$tmp/equal/thin_classic.py" --count-views "$tmp/dg/doomgeneric" "$tmp/choc" "$tmp/equal/classics"
  CMAKE_PREFIX_PATH="$tmp/deps" python3 -B bench/woof.py "$tmp/woof" "$tmp/equal/woof"
  python3 -B bench/boom_family.py prboom-plus "$tmp/prplus" "$tmp/equal/prplus"
  CMAKE_PREFIX_PATH="$prefix" python3 -B bench/boom_family.py dsda-doom "$tmp/dsda" "$tmp/equal/dsda"
)
mkdir "$tmp/equal/results"
for series in 1 2 3 4 5 6; do
  for fixture in MAP03:350 E1M6:350 MAP22:350 MAP03:700; do
    if [ "$series" -gt 3 ] && [ "$fixture" != MAP03:350 ]; then continue; fi
    map=${fixture%:*}; n=${fixture#*:}
    if [ "$map" = E1M6 ]; then wad=$WAD1; else wad=$WAD2; fi
    python3 -B bench/run.py --checked-classic --frame-window --immediate --level "$map" --commands "$n" \
      "$wad" ./boom "$tmp/equal/classics/dg-nowipe" "$tmp/equal/classics/choc-build/src/chocolate-doom" \
      --prboom "$tmp/equal/prplus/build/prboom-plus" --dsda "$tmp/equal/dsda/build/dsda-doom" \
      --woof "$tmp/equal/woof/build/src/woof" > "$tmp/equal/results/$map-$n-$series.json"
  done
done
```

Run without concurrent builds. Use `ninja -C BUILD_DIR -t commands TARGET` to verify `-flto=thin` on compilation and final linking. Each invocation rotates the six engines through all starting positions three times after warmup. Concatenate the first three `view_ns` arrays per input and engine before taking the median. On MAP03-350, report series 4–6 separately, then pool all six arrays for this input. Divide by one million to get milliseconds over the **entire** window. Repeat separately for `wall_ns`. The previous BOOM used exactly the same controls. For an isolated A/B test of BOOM, use 36 alternating pairs per input after one BA warmup. For the texture change repeat the A/B set once and report each set separately as well as the pooled times. Verify count, health, movement, checksum and all remaining output after stripping the two elapsed values.

### Historical mixed-flag builds

The current `sh build.sh` builds `./boom` with ThinLTO. The measured file was named `boom-thin`. To reproduce the recorded binary names from clean exports, build the same sources with `blood build --release --opt 3 --lto thin -o boom-thin --all-errors` and pass `./boom-thin` instead of `./boom`. To reproduce the slower comparison, use `blood build --release --opt 3 -o boom` separately. Keep the two data directories distinct.

Run without parallel builds or other benchmarks. Each invocation rotates the six engines through all six positions three times after one warmup. The settings use dummy SDL drivers. The reference builds count complete player views and check resolution and health. BOOM checks simulation length, final health, motion and a repeatable frame checksum. `--immediate` additionally requires a completed join for every game command. The lengths and input hashes are pinned; `MAP22` selects DEMO3, not DEMO1.

```sh
mkdir "$tmp/measurements"
for fixture in E1M6:350 MAP03:350 MAP22:350 MAP03:700; do
  map=${fixture%:*}; length=${fixture#*:}
  if [ "$map" = E1M6 ]; then wad=$WAD1; else wad=$WAD2; fi
  for mode in immediate timedemo; do
    flag=
    if [ "$mode" = immediate ]; then flag="--immediate --frame-window"; fi
    python3 -B bench/run.py --checked-classic --level "$map" --commands "$length" $flag \
      "$wad" ./boom "$tmp/checked/dg-nowipe" "$tmp/checked/choc-build/src/chocolate-doom" \
      --woof "$tmp/woof-ref/build/src/woof" --dsda "$tmp/ds-ref/build/dsda-doom" \
      --prboom "$tmp/pr-ref/build/prboom-plus" > "$tmp/measurements/$map-$length-$mode.json"
  done
done
printf 'Raw samples: %s/measurements\n' "$tmp"
```

Use the median of each engine's `wall_ns` array divided by one million. The denominator for the percentage saved is the median of the fastest other build. `boom_loop_ns` and internal 35 Hz timers are **not** used to rank engines. There is no input-equivalence claim between different maps or lengths. For an independent before/after comparison, run the two BOOM binaries on the same extracted `take_clip` fixture in both orders, alternating 18 pairs after one warmup. Reject output differences other than elapsed `ns` and the time field on `FRAME_WINDOW`.

### View-to-view timing

Rebuild all reference executables using this revision, including `bench/frame_window.h`. Use the immediate rows above. `--frame-window` requires both `--immediate` and `--checked-classic`; it rejects missing, duplicate or invalid timing records. Each run produces a single `FRAME_WINDOW N N-1 elapsed_ns` line with positive elapsed time. The reference clock is macOS `CLOCK_MONOTONIC`, and BOOM uses `std.perf.now_ns()`. Divide the median `view_ns` by one million for milliseconds per window, not per frame. Exclude the `timedemo` rows from this metric: batch completion is not the same as completing a frame before the next command.

For both the current and previous reports, run the MAP03 350-command immediate invocation two additional times, preserving each JSON separately. Concatenate each program’s three raw `view_ns` arrays before computing its median. Repeat for `wall_ns`. Do not take the median of the three medians or select the fastest series. The [current report](results/m1-pro-adaptive.json) includes six series. Run the immediate rows in this order: MAP03-350, E1M6-350, MAP03-350, MAP22-350, MAP03-700, MAP03-350. Use one warmup per program at the start of each series. The queued rows are separate BOOM throughput checks and do not enter the six-engine view results.

The [new paired measurements](results/adaptive-pairs.json) compare the previous engine and adaptive engine with identical flags, then isolate the flag change on the adaptive engine. For each of the eight rows use one BA warmup followed by 18 alternating pairs starting AB. `pass.IEegn0/control` means the previous source tree, `pass.IEegn0/release` the new tree. These names identify local samples, not required directories. The `boom-thin` suffix denotes ThinLTO. All raw durations are nanoseconds.

### Historical fixed-band results

For [the earlier close-call report](results/m1-pro-window.json), omit ThinLTO.

The paired baseline uses the previous BOOM sources with only the new `src/native/demo.blood` timing instrumentation. Build both in clean directories with the same options. Compare output excluding elapsed `ns` and the timing value on `FRAME_WINDOW`, not frame or interval counts. Use the same one warmup and 12 alternating pairs described above.
