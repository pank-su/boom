# BOOM benchmarks

Astra measured native release builds on an Apple M1 Pro running macOS 26.3, Blood 0.0.19 `--release --opt 3` and Freedoom 0.13.0. Lower wall time is better. These are separate processes, including IWAD loading, startup and shutdown. **They do not measure display FPS, browser speed or the speed of a language.**

## Native CPU rendering

BOOM was fastest of **three tested builds** in offline replay on both maps. Each row is the median of 27 process times per engine: three runs of `bench/run.py`, each with one warmup, nine samples and rotating engine order. The first 350 commands of each campaign’s DEMO1 were shared by all engines. The M1 Pro has eight CPU cores. BOOM used Blood's default worker pool, not a single-core budget. [Raw samples, hashes and immediate-render probe](results/m1-pro-parallel.json).

| Offline replay | BOOM | doomgeneric | Chocolate Doom | BOOM final HP |
|---|---:|---:|---:|---:|
| E1M6, Phase 1 | 48.712 ms | 97.038 ms | 72.258 ms | 64 |
| MAP03, Phase 2 | 38.526 ms | 69.506 ms | 47.325 ms | 108 |

**What changed.** The native loader maps a read-only IWAD. The renderer reuses camera-relative edge calculations and clips to the current viewport. Offline playback and video recording run every game tic in order, capture the dynamic state, then draw up to 16 frames at a time into disjoint buffers. Even the last partial batch is rendered. Frames are consumed in command order. This trades memory and parallel CPU time for throughput. No recorded pixels or simulation results are used as input.

**One frame at a time.** SDL3 play instead parallelizes eight 40-column bands of the current frame and reuses an unchanged status bar. A separate probe called this renderer after each command, with the same untimed screen presentation policy (no display). This is a different executable, not an FPS or input-latency measurement. One run of nine samples per engine gave these medians:

| Immediate replay | BOOM | doomgeneric | Chocolate Doom |
|---|---:|---:|---:|
| E1M6 | 69.346 ms | 97.538 ms | 72.782 ms |
| MAP03 | 57.664 ms | 69.467 ms | 48.002 ms |

Chocolate Doom won the immediate MAP03 test. The ports do not produce identical game states or images. These results do not establish a record across all maps, ports, devices or browser builds. BOOM's 700-command E1M6 attempt was excluded because only 490 tics were simulated before death.

### Before and after

[12 alternating pairs per workload](results/parallel-pairs.json), one warmup per executable. Baseline `6389b04bc3ba6bc3240d5b240ba64cc7c2fd5a59`, candidate source tree `6fbe388996b703fda948c1e47bf5f426651639cb`. The measurements below are independent of the three-engine runs.

| Workload | Before | After | Time saved | Faster pairs |
|---|---:|---:|---:|---:|
| E1M1, 420 scripted frames | 107.353 ms | 37.604 ms | 64.97% | 12/12 |
| E1M6, 350 demo commands | 141.590 ms | 48.612 ms | 65.67% | 12/12 |

In separate instrumented builds, every raw 320×200 frame of both 350-command clips matched the previous BOOM release byte for byte, using both the queued renderer and the immediate path. The E1M1 capture also matched across all 420 frames and PCM bytes. The first frames of 68 maps matched the baseline in native and WebAssembly builds. None of these checks establishes parity with another engine.

## Historical: on-demand textures

Previously BOOM assembled every composite texture at startup. The new loader reserves the same image IDs and defers patch composition until a level requests a texture. No change was made to the tic loop. The comparison uses `e50b190` as the baseline and Git tree `79544da80c62e5bc41a5c3b55db1d1c8a730acec` as the candidate.

| Workload | Before | After | Time saved | Faster pairs |
|---|---:|---:|---:|---:|
| E1M1, 420 scripted frames | 128.569 ms | 108.253 ms | 15.80% | 12/12 |
| E1M6, 350 demo commands | 162.733 ms | 143.469 ms | 11.84% | 12/12 |

[Raw pairs and SHA-256 digests](results/texture-pairs.json). Each executable warmed up once. The measurement order alternated for 12 pairs. BOOM finished E1M1 at 52 HP and E1M6 at 64 HP. The savings include loading time, so do not extrapolate these percentages to sustained frame rates.

The benchmark checks final state and a sampled checksum. Separate byte comparisons found no change to 420 raw E1M1 frames, the PCM stream, the first frames of all 68 maps or the four DEMO1 state traces with and without monsters. These checks compare two BOOM builds, not BOOM against the original renderer.

```sh
python3 bench/render-pairs.py /path/to/before /path/to/after /path/to/freedoom1.wad --commands 350
```

### Historical three-engine run

The first 350 commands of Phase 1 DEMO1 on E1M6, one warmup, nine timed runs per engine, rotating order. Median wall times from the [independent three-engine run](results/m1-pro-textures.json) differ slightly from the paired measurements above.

| Engine | Median | Commands/s |
|---|---:|---:|
| BOOM | 144.125 ms | 2,428.4 |
| doomgeneric | 96.314 ms | 3,633.9 |
| Chocolate Doom | 72.703 ms | 4,814.1 |

All three receive the same input but produce different game states and images. That older BOOM build took longer than both C implementations. The run deliberately stops before the player dies. In the 700-command test BOOM simulates only 490 tics, so that result is rejected.

## Protocol and reproduction

`run.py` checks the selected campaign’s IWAD hash, preserves the demo header and appends the end marker. It uses `perf_counter_ns`, not the internal tic timer. Audio, screen presentation and the initial timed wipe are off. Software rendering remains enabled. Chocolate Doom uses `-noblit`; doomgeneric converts the framebuffer but has an empty `DG_DrawFrame`.

The C references must report the expected number of gametics and exit with 0 or 255. Their health is not checked. BOOM must process every command, move, finish alive, and repeat its sampled checksum, movement count and final HP. Passing this check does not imply synchronized play.

### Reproduce

Build BOOM first. From the repository root, build the reference programs in a fresh directory. `references.py` modifies copies of the pinned sources. `null.c` is a platform adapter for the reference build only. Do not run untrusted build trees.

```sh
brew install cmake ninja sdl2-compat
tmp=$(mktemp -d)
git clone https://github.com/ozkl/doomgeneric.git "$tmp/dg"
git -C "$tmp/dg" checkout --detach e257a09527062bfb986b6e5e0780839b6cbd5b71
git clone https://github.com/chocolate-doom/chocolate-doom.git "$tmp/choc"
git -C "$tmp/choc" checkout --detach 410d96855b5df5410ff591a90efeafa889119224
python3 bench/references.py "$tmp/dg/doomgeneric" "$tmp/choc" "$tmp/build"
for trial in 1 2 3; do
  python3 bench/run.py --level E1M6 --commands 350 /path/to/freedoom1.wad ./boom "$tmp/build/dg-nowipe" "$tmp/build/choc-build/src/chocolate-doom" || exit 1
  python3 bench/run.py --level MAP03 --commands 350 /path/to/freedoom2.wad ./boom "$tmp/build/dg-nowipe" "$tmp/build/choc-build/src/chocolate-doom" || exit 1
done
```

For each map and engine, pool the three `wall_ns` arrays and take their median, not the median of the three summaries. `boom_loop_ns` is only a BOOM diagnostic. To reproduce the immediate probe, use a separate clean checkout of the candidate code, extract `immediate_probe.diff` from the JSON report using `jq -jr`, apply it with `git apply`, rebuild and run each map once. Keep this probe out of the offline sample set.

## Historical runs

These runs used different gameplay code. Only compare timings across builds when the input window and the underlying simulation agree.

- **Weapon overlays, 350 commands.** [Measurements](results/m1-pro-psprite.json) for game tree `2eb660c0e01cce21152f1bb7195f87e225a66f0e`: BOOM 160.665 ms, doomgeneric 95.049 ms, Chocolate Doom 70.595 ms. [Weapon tests](results/psprite-weapons.json) matched all 15 tracked fields over 4,995 tics. [Full demo traces](results/psprite-parity.json) show matching movement for the first 207 tics on E1M6 and 407 on MAP03. The first random-index differences occur earlier, at zero-based tics 43 and 338.
- **Fixed-point movement, 700 commands.** [Engine and renderer results](motion.md).
- **Arsenal, BSP and mixer, 700 commands.** [Samples](results/m1-pro-arsenal.json): BOOM 272.445 ms, doomgeneric 166.805 ms, Chocolate Doom 107.895 ms. The mixer is not run in timedemo mode.
- **First alpha, 700 commands.** [Samples](results/m1-pro.json) for `7be435a`: BOOM 394.675 ms, doomgeneric 163.723 ms and Chocolate Doom 3.1.1 106.314 ms. This setup used Apple Clang 17, SDL3 3.4.14 and SDL2-compat 2.32.70.
- **First spatial indexing pass.** [Paired samples](results/optimization.json) against `7be435a`: E1M1 fell from 166.140 to 135.842 ms (18.2%); E1M6 fell from 398.570 to 268.688 ms (32.6%). The 128-unit grid, projection bins, 64×64 addressing and conditional tinting preserved 420 E1M1 frames and 68 initial map frames. This does not cover subsequent gameplay changes.
