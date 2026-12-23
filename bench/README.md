# BOOM benchmarks

Astra measured native release builds on an Apple M1 Pro running macOS 26.3, Blood 0.0.19 `--release --opt 3` and Freedoom 0.13.0. Lower wall time is better. These are separate processes, including IWAD loading, startup and shutdown. **They do not measure display FPS, browser speed or the speed of a language.**

## On-demand textures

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

## Same input across three engines

The first 350 commands of Phase 1 DEMO1 on E1M6, one warmup, nine timed runs per engine, rotating order. Median wall times from the [independent three-engine run](results/m1-pro-textures.json) differ slightly from the paired measurements above.

| Engine | Median | Commands/s |
|---|---:|---:|
| BOOM | 144.125 ms | 2,428.4 |
| doomgeneric | 96.314 ms | 3,633.9 |
| Chocolate Doom | 72.703 ms | 4,814.1 |

All three receive the same input but produce different game states and images. BOOM still takes longer than both C implementations. The run deliberately stops before the player dies. In the 700-command test BOOM simulates only 490 tics, so that result is rejected.

`run.py` checks the Phase 1 IWAD hash, preserves the demo header and appends the end marker. It uses `perf_counter_ns`, not the internal tic timer. Audio, screen presentation and the initial timed wipe are off. Software rendering remains enabled. Chocolate Doom uses `-noblit`; doomgeneric converts the framebuffer but has an empty `DG_DrawFrame`.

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
python3 bench/run.py /path/to/freedoom1.wad ./boom "$tmp/build/dg-nowipe" "$tmp/build/choc-build/src/chocolate-doom"
```

## Historical runs

These runs used different gameplay code. Only compare timings across builds when the input window and the underlying simulation agree.

- **Weapon overlays, 350 commands.** [Measurements](results/m1-pro-psprite.json) for game tree `2eb660c0e01cce21152f1bb7195f87e225a66f0e`: BOOM 160.665 ms, doomgeneric 95.049 ms, Chocolate Doom 70.595 ms. [Weapon tests](results/psprite-weapons.json) matched all 15 tracked fields over 4,995 tics. [Full demo traces](results/psprite-parity.json) show matching movement for the first 207 tics on E1M6 and 407 on MAP03. The first random-index differences occur earlier, at zero-based tics 43 and 338.
- **Fixed-point movement, 700 commands.** [Engine and renderer results](motion.md).
- **Arsenal, BSP and mixer, 700 commands.** [Samples](results/m1-pro-arsenal.json): BOOM 272.445 ms, doomgeneric 166.805 ms, Chocolate Doom 107.895 ms. The mixer is not run in timedemo mode.
- **First alpha, 700 commands.** [Samples](results/m1-pro.json) for `7be435a`: BOOM 394.675 ms, doomgeneric 163.723 ms and Chocolate Doom 3.1.1 106.314 ms. This setup used Apple Clang 17, SDL3 3.4.14 and SDL2-compat 2.32.70.
- **First spatial indexing pass.** [Paired samples](results/optimization.json) against `7be435a`: E1M1 fell from 166.140 to 135.842 ms (18.2%); E1M6 fell from 398.570 to 268.688 ms (32.6%). The 128-unit grid, projection bins, 64×64 addressing and conditional tinting preserved 420 E1M1 frames and 68 initial map frames. This does not cover subsequent gameplay changes.
