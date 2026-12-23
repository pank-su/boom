# BOOM benchmarks

## Native: eight engines at the same viewport size

BOOM had the lowest median time in both series on each input. PureDOOM was second in all eight series. The numbers below are **milliseconds between the first and last completed views**, not FPS or time per frame. Each cell pools 48 runs on an eight-core Apple M1 Pro with ThinLTO. There were 349 intervals for 350 commands and 699 for 700.

| Map | Commands | BOOM | PureDOOM | Chocolate Doom | Headless Doom | doomgeneric | Woof | PrBoom+ | DSDA-Doom | Less time vs PureDOOM |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| E1M6 | 350 | 29.701 | 48.474 | 52.792 | 53.589 | 77.510 | 101.467 | 76.496 | 78.461 | 38.73% |
| MAP03 | 350 | 21.598 | 25.252 | 27.598 | 30.957 | 52.040 | 41.087 | 36.993 | 37.781 | 14.47% |
| MAP22 | 350 | 19.129 | 23.553 | 26.503 | 29.458 | 51.310 | 39.307 | 36.612 | 38.801 | 18.79% |
| MAP03 | 700 | 44.322 | 56.401 | 60.937 | 67.431 | 110.010 | 94.227 | 84.261 | 84.993 | 21.42% |

BOOM finished first in 186 of 192 rounds for the view interval and 187 of 192 for the full process. Its median process time was also lowest in every series. Both metrics exclude display presentation. BOOM uses parallel rendering; this is not a single-core comparison.

**Workload limits.** The engines replayed identical commands but did not always reach the same state. Final HP (BOOM vs all controls): E1M6 64 vs 100, short MAP03 108 vs 108, MAP22 55 vs 100, long MAP03 68 vs 80. Long MAP03 includes the short prefix. These are four workloads on three maps, not four independent demos or a ranking of every port.

**Correction.** Checking the 320×200 framebuffer alone missed a smaller 288×144 game view in the default Chocolate Doom configuration. The new runs explicitly set its view to 320×168 and reject any other viewport in all seven references. Do not combine earlier results with these. The BOOM executable did not change.

[Raw runs, hashes and process medians](results/m1-pro-eight.json) · [Build and repeat the comparison](eight.md)

## Historical: guarded texture stepping

BOOM had the lowest median in each of 15 series on an eight-core Apple M1 Pro, both for the process and for the interval between the first and last completed views. All six engines used ThinLTO. This comparison covers four inputs on three maps, not all games, platforms or ports.

[Raw six-engine runs](results/m1-pro-texstep.json) · [Paired BOOM runs](results/texstep-pairs.json) · [Reproduction steps](six.md#all-six-with-thinlto)

**Primary experiment.** Median milliseconds across 54 measurements per engine per input. The window excludes startup and first-frame work. Saved = 1 − BOOM / Chocolate Doom, using unrounded medians. Chocolate Doom was the closest competitor in every row.

| Map | Commands | Intervals | BOOM | Chocolate Doom | doomgeneric | Woof | PrBoom+ | DSDA-Doom | Saved |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| E1M6 | 350 | 349 | 29.927 | 47.473 | 77.471 | 100.683 | 76.392 | 79.359 | 36.96% |
| MAP03 | 350 | 349 | 22.392 | 23.654 | 52.355 | 41.079 | 37.127 | 38.000 | 5.33% |
| MAP22 | 350 | 349 | 18.776 | 23.234 | 51.140 | 38.883 | 36.365 | 38.770 | 19.19% |
| MAP03 | 700 | 699 | 44.752 | 52.182 | 109.207 | 91.832 | 83.931 | 84.594 | 14.24% |

**Short MAP03 repeat.** The previous build lost its separate repeat here. This build led by 5.33% in the main experiment and 8.88% in the additional 54 rounds. Pooling all 108 observations per engine gives 21.677 ms vs 23.577 ms (8.06% less time, 100/108 wins). BOOM led in each of the six individual series, by 2.08–9.32%. The longer MAP03 run includes the shorter prefix.

**Across all inputs.** BOOM won 198/216 windows in the primary experiment. Including the repeat, it won 249/270 windows and 266/270 process comparisons across 1,620 timed launches. These headless 320×200 runs include simulation and software rendering, not sound or presentation. BOOM timestamps follow HUD rendering and the worker joins. The other engines timestamp after `R_RenderPlayerView`. Identical input does not imply identical states: E1M6 ends at 64 HP in BOOM and 100 HP in the controls. This does not measure display FPS or programming-language speed.

**Change.** Astra replaced per-pixel division on power-of-two wall heights with a 24-bit fractional step. Near integer boundaries and outside the supported numeric range, the renderer uses the previous floating-point expression. Empty portal spans no longer call the drawing functions. In two alternating A/B sets, BOOM beat its preceding build in 231/288 windows. Pooled median time fell by 1.62% on E1M6, 4.51% on short MAP03, 9.07% on MAP22 and 1.62% on long MAP03. E1M6 was 0.71% slower in the first set and 2.23% faster in the second. Absolute times varied with system load; no samples were removed.

**Verification.** 110 Blood tests and 12 Python tests passed on a clean build. Both native rendering modes reproduced 1,400 different frame positions byte for byte. State and weapon traces, the separate 420-frame recording, PCM and save bytes matched. SDL smoke and replay tests exercised pool widths 1, 2, 3, 4, 5, 6, 8 and 12. The browser build started all 68 maps and matched the previous build on 350 steps each on four maps, including audio.

## Browser: Canvas transfer on the published WASM module

The new JavaScript host writes one 32-bit RGBA word per pixel instead of assigning four bytes. It retains a byte-at-a-time path for unaligned buffers and non-little-endian hosts. Both BOOM hosts ran the **same** WebAssembly module from [Pages run 51349552686](https://github.com/pank-su/boom/actions/runs/51349552686). “Previous” here means the host from commit `5ab7ab9`, not a claim about the current deployment.

[Raw samples, checksums and method](results/chrome-packed.json) · Apple M1 Pro, headless Chrome 159. Median milliseconds for 350 live tics, including rendering and Canvas transfer, not loading, display sync or Web Audio playback.

| Freedoom 0.13.0 | Previous | Packed | Time saved |
|---|---:|---:|---:|
| E1M1 | 126.40 | 96.30 | 23.81% |
| E1M6 | 147.30 | 117.30 | 20.37% |
| MAP03 | 137.65 | 107.60 | 21.83% |
| MAP22 | 120.85 | 91.00 | 24.70% |

The packed path was faster in all 48 alternating pairs on a regular 2D canvas. An independent comparison covered every 24-bit RGB color and 1,400 rendered frames, including automap, with no byte differences.

On shareware DOOM 1.9 E1M1, a separate three-way experiment used OffscreenCanvas and cycled through all six program orders. These are elapsed times, not display FPS.

| Scenario | Previous | Packed | BLOOM | BLOOM / packed |
|---|---:|---:|---:|---:|
| still | 125.25 | 94.55 | 328.80 | 3.48× |
| turn | 118.10 | 87.35 | 301.35 | 3.45× |
| moveFire | 122.80 | 91.85 | 301.85 | 3.29× |

The packed host beat both alternatives in 54/54 rounds. BOOM generates 22.05 kHz mono samples, [BLOOM](https://github.com/R44VC0RP/bloom/tree/18a62818bd911354dfeb159e6ab0f2c1d4730620) generates 44.1 kHz stereo. The games followed similar controls but different trajectories. The comparison with the previous BOOM host isolates the effect of this change.

## Historical: BOOM vs BLOOM with guarded texture stepping

[Chrome 159 results and hashes](results/chrome-bloom-texstep.json) compare this **local** BOOM build with the [BLOOM](https://github.com/R44VC0RP/bloom/tree/18a62818bd911354dfeb159e6ab0f2c1d4730620) module on shareware DOOM 1.9 E1M1, skill index 2. This is separate from the native test and does not imply deployment.

| 350 active tics | BOOM, ms | BLOOM, ms | BLOOM / BOOM |
|---|---:|---:|---:|
| still | 69.15 | 324.85 | 4.70× |
| turn | 60.00 | 295.95 | 4.93× |
| moveFire | 63.90 | 297.35 | 4.65× |
| still + canvas | 124.95 | 330.35 | 2.64× |
| turn + canvas | 116.65 | 302.10 | 2.59× |
| moveFire + canvas | 120.10 | 301.95 | 2.51× |

BOOM won all 72 pairs. Each row has a warmup and 12 alternating pairs from fresh instances. The canvas rows include pixel conversion and OffscreenCanvas transfer. Both engines generate audio, but BOOM uses 22.05 kHz mono and BLOOM 44.1 kHz stereo. No page loading, display sync or Web Audio playback is timed. The controls express the same intent, not the same trajectory. Both spent 15 bullets in moveFire; BOOM finished at 101 HP and BLOOM at 100 HP.

## Historical: actor visibility and incremental room updates

Astra measured six ThinLTO builds on an eight-core Apple M1 Pro. BOOM led on full process time in all four cases. For the interval between completed views, three cases favored BOOM by 7.82–36.55%. The shorter MAP03 run was a close call: the ranking changed on repetition.

[Raw six-engine series and repeat](results/m1-pro-visibility.json) · [Paired BOOM runs](results/visibility-pairs.json) · [Reproduce](six.md#all-six-with-thinlto)

**Primary experiment.** Median milliseconds across 54 measurements per engine per input. The window starts after the first view and ends after the last. Saved = 1 − BOOM / Chocolate Doom, using unrounded medians. Chocolate Doom was the closest competitor in every row.

| Map | Commands | Intervals | BOOM | Chocolate Doom | doomgeneric | Woof | PrBoom+ | DSDA-Doom | Saved |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| E1M6 | 350 | 349 | 30.270 | 47.706 | 77.793 | 101.053 | 76.979 | 78.358 | 36.55% |
| MAP03 | 350 | 349 | 23.158 | 23.751 | 52.426 | 41.254 | 37.300 | 38.011 | 2.50% |
| MAP22 | 350 | 349 | 20.681 | 23.470 | 51.462 | 39.110 | 36.797 | 38.888 | 11.88% |
| MAP03 | 700 | 699 | 48.465 | 52.575 | 110.147 | 92.943 | 84.621 | 85.409 | 7.82% |

BOOM won 195/216 windows and 215/216 whole-process rounds. **Short MAP03 repeat:** another 54 rounds with the same binaries favored Chocolate Doom (23.765 ms vs 23.850 ms). Pooling all 108 raw observations per engine gives 23.626 ms for BOOM and 23.754 ms for Chocolate Doom; BOOM won 63/108. The 0.54% pooled advantage is not a stable lead. With the repeat included there were 1,620 measured launches. BOOM won 221/270 windows and 268/270 process comparisons. The longer MAP03 run contains the shorter prefix.

All ports drew 320×200 views for the full input with sound and presentation off. BOOM completed each join and HUD before the timestamp; the controls timestamped the return of `R_RenderPlayerView`. These are not identical simulations. For instance, BOOM finished E1M6 with 64 HP and the controls with 100 HP. The numbers do not measure display FPS or rank programming languages.

**Changes vs the preceding BOOM.** The player sector is looked up once per thinker pass. The REJECT matrix can rule out a sight line before angle calculations, without bypassing hearing or changing lastlook. A worker receives the full room list once per level, then just changed heights, lights and surface IDs. Sector preparation stays outside the inlined column path. A separate alternating A/B comparison won 104/144 windows and reduced median time by 1.46–2.65% per input. The six-lane experiment was slower and is not included in the build.

**Correctness checks.** Clean builds passed 106 Blood and 12 Python tests. Both native rendering modes reproduced 1,400 distinct frame positions byte for byte. Actor and weapon traces, save bytes, a separate 420-frame recording and PCM matched the previous BOOM. Native smoke and replay checks covered pool widths 1, 2, 3, 4, 5, 6, 8 and 12. The WebAssembly build started all 68 maps and matched the previous build on 350 steps each on four maps, including audio.

## Historical: browser comparison before guarded texture stepping

[Chrome timings and hashes](results/chrome-bloom.json) compare the earlier local BOOM build with the [BLOOM](https://github.com/R44VC0RP/bloom/tree/18a62818bd911354dfeb159e6ab0f2c1d4730620) WebAssembly binary on one shareware DOOM 1.9 E1M1 map, skill index 2. This is separate from the native Freedoom experiment. It does not measure a deployed BOOM update.

| 350 active tics | BOOM, ms | BLOOM, ms | BLOOM / BOOM |
|---|---:|---:|---:|
| still | 70.25 | 325.20 | 4.63× |
| turn | 62.30 | 297.25 | 4.77× |
| moveFire | 66.40 | 296.65 | 4.47× |
| still + canvas | 126.10 | 329.60 | 2.61× |
| turn + canvas | 118.00 | 301.45 | 2.56× |
| moveFire + canvas | 122.15 | 301.95 | 2.47× |

Chrome 159, one warmup then 12 alternating pairs per row. BOOM won 72/72. Both programs rendered every tic and produced sound. The canvas rows include pixel conversion as used by each host and an OffscreenCanvas copy. No display sync, page loading or audio playback. BOOM generates 22.05 kHz mono; BLOOM generates 44.1 kHz stereo. Similar commands do not produce identical paths: both spent 15 bullets in moveFire, but final health differed (101 vs 100).

## Historical: matched ThinLTO before visibility changes

Astra rebuilt the five controls with Apple Clang ThinLTO, then compared them with the native Blood ThinLTO build on an eight-core Apple M1 Pro. BOOM led on three of four inputs between rendered views and on all four when including startup and shutdown. The exception was **MAP03 at 350 commands**. Over 349 intervals BOOM took 0.205 ms more than Chocolate Doom, and won 24 of 54 rounds. This supersedes the earlier mixed-flag comparison below.

**Median milliseconds between completed views** (lower is better). Each row pools 54 rounds from three series. Saved = 1 − BOOM time / Chocolate Doom time, using unrounded medians. Negative means BOOM took longer.

| Map | Commands | Intervals | BOOM | Chocolate Doom | doomgeneric | Woof | PrBoom+ | DSDA-Doom | Saved |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| E1M6 | 350 | 349 | 31.632 | 47.527 | 77.535 | 100.404 | 76.534 | 78.135 | 33.44% |
| MAP03 | 350 | 349 | 23.850 | 23.645 | 52.367 | 41.118 | 37.147 | 37.876 | -0.87% |
| MAP22 | 350 | 349 | 21.220 | 23.273 | 51.165 | 38.977 | 36.611 | 38.805 | 8.83% |
| MAP03 | 700 | 699 | 49.621 | 52.428 | 110.085 | 92.839 | 84.423 | 85.244 | 5.35% |

[Earlier run](results/m1-pro-all-thin.json) · [Before the scheduler change](results/m1-pro-all-thin-before.json) · [Paired BOOM measurements](results/merge-cost-pairs.json) · [Reproduction steps](six.md#all-six-with-thinlto)

**Protocol.** Each six-engine run includes 1,296 measured launches, not counting warmups. In that run BOOM won 170 of 216 view windows and 215 of 216 whole-process rounds. The longer MAP03 run includes the shorter prefix. Its first series favored Chocolate Doom, and the next two favored BOOM. No series were discarded. BOOM measures after worker joins and HUD drawing, while controls timestamp the return from `R_RenderPlayerView`. Audio and presentation are off. All programs completed the same number of 320×200 views on the same input but did not simulate the same state. On E1M6, for instance, BOOM finished with 64 HP and the controls with 100 HP. This is not a universal ranking.

**Change.** The thread drawing the first strip also assembles the image. When balancing five lanes, BOOM now adds 1/32 of total measured drawing time to the caller’s cost estimate. This changes only the next frame’s strip widths. In a separate alternating comparison BOOM reduced median view time by 1.55% on short MAP03. Across four inputs it won 93 of 144 pairs, a small improvement rather than a consistent win on every launch.

**Verification.** The native change passed 103 Blood tests and 12 Python tests. The immediate and queued renderers each matched all 1,400 distinct frame positions in the previous BOOM, including the long MAP03 input. State traces, the separate 420-frame recording, PCM and save bytes matched. SDL smoke and replay checks passed with worker pool widths 1, 2, 3, 4, 5, 6, 8 and 12. The shared engine and browser sources were unchanged.

## Historical: ThinLTO for BOOM only

BOOM had the lowest median on four replay inputs against five other ports, both between rendered views and from launch to exit. The closest case was MAP03 at 350 commands: BOOM won 52 of 54 view windows. Across all inputs, BOOM won **106 of 108 windows** and all 108 process-time rounds. Every round launched six native programs, for 648 measurements excluding warmups. The longer MAP03 run overlaps the shorter one.

**Milliseconds between first and last rendered views, lower is better.** Saved = 1 − BOOM median / Chocolate Doom median, using unrounded times. There is one fewer interval than commands. [Raw runs](results/m1-pro-adaptive.json) · [Build and reproduce](six.md#measurements).

| Map | Commands | Intervals | Rounds | BOOM | Chocolate Doom | doomgeneric | Woof | PrBoom+ | DSDA-Doom | Saved |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| E1M6 | 350 | 349 | 18 | 29.615 | 50.582 | 85.222 | 100.739 | 76.746 | 80.338 | 41.45% |
| MAP03 | 350 | 349 | 54 | 23.048 | 25.119 | 57.829 | 41.965 | 37.080 | 39.411 | 8.24% |
| MAP22 | 350 | 349 | 18 | 20.454 | 24.561 | 56.432 | 39.560 | 36.636 | 40.188 | 16.72% |
| MAP03 | 700 | 699 | 18 | 46.949 | 55.166 | 121.778 | 94.368 | 84.733 | 89.203 | 14.90% |

Astra ran the same verified Freedoom 0.13.0 input per row on an eight-core M1 Pro, macOS 26.3 arm64. BOOM used Blood 0.0.19 `--release --opt 3 --lto thin`, default pool size, and a full software frame before each next command. No display, audio or batch rendering in this comparison. Hooks, view counts and state differences are described below. BOOM and the controls do not do identical work: E1M6 ends at 64 HP in BOOM and 100 HP in Chocolate Doom. These measurements do not show visual parity, display latency, relative language speed or a universal record.

**Build and load matter.** The [first run without ThinLTO](results/m1-pro-adaptive-plain.json) led only E1M6 between views. Short MAP03 took 26.787 ms against 25.539 ms for Chocolate Doom. The two six-engine runs were separate, with variable background load. Do not attribute their whole difference to compiler flags. In [alternating tests on the same code](results/adaptive-pairs.json), enabling ThinLTO reduced median process time in all eight live and queued workloads and won 136 of 144 pairs. Comparing the old and new engine with ThinLTO on both, the new engine won 115 of 144 pairs. Queued E1M6 was essentially flat (0.11% slower). Without ThinLTO the new engine won only 59 of 144 pairs.

**Engine changes.** Five rendering lanes start at 64 columns each. After the join, the caller shifts boundaries by at most 12 pixels for the next tic, keeping each band between 32 and 96 pixels. The projection bins stay tied to global screen coordinates. The caller projects actor sprites once in map order, and the workers receive visible sprites instead of full AI snapshots. Each offline queue slot retains its own status bar. The single-viewport browser path does not use native worker timings.

**Validation.** Clean builds passed 102 Blood and 12 Python tests. The immediate and queued paths matched the previous BOOM byte for byte at 1,400 distinct frame positions. Movement and weapon traces, the 420-frame recording, PCM and save bytes matched. Native replays and SDL smoke ran at pool widths 1, 2, 3, 4, 5, 6, 8 and 12. The browser build matched 68 starts and 350-frame sequences on four of those maps. The source tree `cc3bdec0bd106fb0f7a5e24bfba31f21bc2473db` was measured before the native build script switched to ThinLTO. The script’s `boom` and the measured `boom-thin` had the same executable instructions but different file hashes.

## Historical: fixed bands between the first and last rendered views

Astra measured native release builds on an eight-core Apple M1 Pro, macOS 26.3 arm64, Blood 0.0.19 `--release --opt 3` and Freedoom 0.13.0. BOOM finished each view before the next game tic. The window starts **after** the first view and ends after the last. This removes startup and teardown while keeping the intervening simulation and software rendering. It is not a GPU, browser, display FPS or latency test.

**Median milliseconds per window** (lower is better). The last column counts rounds in which BOOM finished the window faster than all five controls. [Raw samples, counts, hashes and paired comparisons](results/m1-pro-window.json) · [Build and run](six.md#measurements).

| Map | Commands | Intervals | Rounds | BOOM | Chocolate Doom | doomgeneric | Woof | PrBoom+ | DSDA-Doom | Wins |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| E1M6 | 350 | 349 | 18 | 32.560 | 51.041 | 86.329 | 102.012 | 77.444 | 81.356 | 18 |
| MAP03 | 350 | 349 | 54 | 25.446 | 25.445 | 58.767 | 42.665 | 37.725 | 40.149 | 26 |
| MAP22 | 350 | 349 | 18 | 21.791 | 24.836 | 57.506 | 40.187 | 37.310 | 40.672 | 16 |
| MAP03 | 700 | 699 | 18 | 53.877 | 56.234 | 123.349 | 95.681 | 85.763 | 90.743 | 17 |

BOOM led three windows. MAP03 at 350 commands was too close to call: the first series differed by about a microsecond. Two additional series reversed the order once. Across all 54 rounds, Chocolate Doom had a slightly lower median (25.445000 vs 25.446417 ms); BOOM won 26 rounds. The longer MAP03 run includes the shorter prefix. With loading and shutdown included, BOOM had the lowest median on all four inputs and won 107 of 108 rounds. The 648 process launches exclude warmups. Do not treat the extra MAP03 runs as independent maps.

BOOM samples after `draw_live` returns, including its HUD and worker joins. The five instrumented controls sample just after `R_RenderPlayerView`; later HUD or border work falls inside the following interval. These are comparable view-to-view windows, not identical rendering operations. All programs counted one 320×200 view per command, with the same input but different game states. For example, BOOM finished E1M6 with 64 HP and Chocolate Doom with 100 HP. All other limitations in the historical protocol below still apply.

**Change from the previous build.** The renderer borrows writable pixel and depth slices, reuses distance and shade calculations for floors and ceilings at the camera sector's heights, skips projections that cannot narrow a portal, and merges finished bands first. Idle enemies still at their spawn coordinates reuse the original map sector. A separate alternating comparison against the same BOOM baseline with only the timer patch showed 6.72–10.52% less whole-process time across eight workloads (96 of 96 pairs faster). The four immediate windows took 8.47–11.28% less time. This is a comparison against earlier BOOM, not against other ports.

The native candidate passed 96 Blood and 12 Python tests. Separate dump builds matched the previous BOOM at all 1,400 distinct frame positions in both immediate and queued modes, with matching movement and weapon traces. The 420-frame recording and PCM stream matched too. Browser checks matched 68 starts and 350-frame sequences on four of those maps. The benchmark code tree was `eb17f7cd605cd2df59fcc45c3d325a54df25474f`; the report was added afterwards.

## Historical: six engines, three maps, two rendering paths

BOOM had the lowest median process time in all eight rows. It finished first in 140 of 144 rounds. Each round launched all six programs separately. Each row includes 18 measured rounds after a warmup, with the starting order rotated three times through the field. The `immediate` rows draw the current frame to completion before accepting the next command. The `timedemo` rows let BOOM render snapshots in batches. The controls are the same in both sets.

**Median milliseconds per process**, including startup, loading, software rendering and shutdown. The last column is the reduction relative to Chocolate Doom, the fastest control. [All 864 samples, per-run counts, paired measurements and hashes](results/m1-pro-six.json). Source tree `ef9b470f9117ccfefc36df3f7e7caabbd966be8b`.

| BOOM path | Map | Tics | BOOM | Chocolate Doom | doomgeneric | Woof | PrBoom+ | DSDA-Doom | Saved |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| immediate | E1M6 | 350 | 50.270 | 73.472 | 97.092 | 225.158 | 296.692 | 305.846 | 31.58% |
| immediate | MAP03 | 350 | 40.973 | 47.425 | 69.752 | 164.086 | 254.830 | 262.135 | 13.61% |
| immediate | MAP22 | 350 | 37.206 | 46.668 | 68.202 | 162.512 | 254.299 | 262.447 | 20.28% |
| immediate | MAP03 | 700 | 74.645 | 78.064 | 134.160 | 217.359 | 302.902 | 312.373 | 4.38% |
| timedemo | E1M6 | 350 | 45.479 | 72.612 | 97.064 | 224.654 | 296.565 | 304.874 | 37.37% |
| timedemo | MAP03 | 350 | 36.731 | 47.536 | 69.644 | 165.256 | 254.836 | 261.947 | 22.73% |
| timedemo | MAP22 | 350 | 35.561 | 47.027 | 68.311 | 161.825 | 254.559 | 262.377 | 24.38% |
| timedemo | MAP03 | 700 | 61.849 | 78.029 | 134.037 | 217.423 | 302.719 | 312.347 | 20.74% |

**Workloads.** The 350-command inputs are Phase 1 DEMO1 (E1M6), Phase 2 DEMO1 (MAP03) and Phase 2 DEMO3 (MAP22). MAP03 also uses a longer 700-command prefix that overlaps the short one. These are all the classic single-player demo headers supported by BOOM in the two pinned IWADs. Multiplayer recordings were excluded, not converted. BOOM died before 700 commands on E1M6 and MAP22; these failed workloads are not timed. No single-core, browser or universal speed record is implied. Startup costs matter here, especially on the shorter clips. The engines do not simulate identical states: BOOM finished MAP22 at 55 HP while the reference ports finished at 100 HP.

**Frame-count correction.** On the two original C builds a 350-tic run drew 349 views; the first tic was processed before the display loop. The optional `--count-views` adapters add a single initial display after graphics setup, not an extra game tic. The new comparison rejects any mismatch between command and view counts. All five controls report a 320×200 buffer on every counted view and positive final health. For PrBoom+ and DSDA-Doom, `boom_family.py` disables the timed wipe, bypasses the final display upload and logs the counters instead of the completion dialog. Software rendering stays enabled. These are separate benchmark builds, not stock executable measurements. Older results below used gametic counts only for Chocolate Doom and doomgeneric.

**BOOM changes.** Clip vertical patch posts once, reserve image storage, avoid copying actors whose timers do not expire and narrow the visibility search to grid columns crossed within each row. Against the previous worker tree `f3dfd08b3f6f75374a9bb6fe1f2c81cdae8f5fe2`, median process time fell 2.37–4.92% in a separate alternating A/B run (86 of 96 pairs faster). Separate instrumented builds reproduced all 1,400 distinct frame positions and movement and weapon traces from the previous BOOM, including the 700-tic MAP03 prefix, in both render paths. The 420-frame recording and PCM stream also matched. These tests establish regression coverage, not parity with the C ports.

See [the six-engine build instructions](six.md) to reproduce the measurements.

## Historical: per-frame and queued rendering, four engines

**BOOM had the lowest median process time in all four tests.** In `immediate` mode it finishes the same 320×200 frame used by the SDL game loop before advancing to the next command. It does not display the frame or wait for the real-time clock. In `timedemo` mode it can draw independent snapshots in batches. The reference executables are unchanged between rows. These are native throughput tests, not measurements of interactive latency.

| BOOM path | Map | BOOM | Chocolate Doom | doomgeneric | Woof | Time saved vs. runner-up |
|---|---|---:|---:|---:|---:|---:|
| immediate | E1M6 | 51.574 ms | 71.649 ms | 96.281 ms | 221.878 ms | 28.02% |
| immediate | MAP03 | 42.079 ms | 46.796 ms | 69.179 ms | 161.470 ms | 10.08% |
| timedemo | E1M6 | 47.532 ms | 71.702 ms | 95.812 ms | 221.871 ms | 33.71% |
| timedemo | MAP03 | 37.955 ms | 46.822 ms | 68.981 ms | 161.863 ms | 18.94% |

[Raw samples, checksums, Woof completion records and binary hashes](results/m1-pro-live.json) · BOOM source tree `f3dfd08b3f6f75374a9bb6fe1f2c81cdae8f5fe2`. Each cell pools three series of 12 measured runs after one warmup per series. The order rotates after each round. BOOM finished first in 140 of the 144 measured rounds. For each engine and map, the input was the first 350 commands of DEMO1 from the corresponding Freedoom campaign. BOOM finished at 64 HP and 108 HP respectively. The 700-command E1M6 attempt still fails the live interval check at 490 simulated tics.

This comparison uses each engine's own CPU implementation, not a single-core budget. BOOM uses the default Blood pool on an eight-core M1 Pro. The native window and `immediate` now reuse workers for the lifetime of a level. The caller renders the leftmost band while up to four workers draw the rest, with a short bounded spin before parking. The workers share immutable geometry, not mutable simulation state. The offline queue is separate. Neither path skips frames or reads precomputed results. The browser does not use these threads.

The engines differ in gameplay, renderer, initialization and framebuffer conversion. Woof, for example, finished E1M6 at 100 HP, not 64. The results apply to the pinned builds and inputs, not every port or platform. The previous BOOM release and this tree produced **identical bytes** for both clips in separate dump builds: 350 frames per map, with one and five threads in `immediate` and eight in `timedemo`. All 420 E1M1 recording frames and the PCM stream matched too. Frame dumping was disabled for timing.

Against BOOM `6389b04`, alternating 12 pairs saved 66.14% on E1M1 recording logic without file output (106.517 → 36.069 ms) and 66.73% on E1M6 offline replay (143.671 → 47.801 ms). All 12 pairs per workload improved. Those are independent measurements, not the table above.

## Historical: first parallel renderer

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

### Before and after the first parallel renderer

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

## Earlier benchmarks: protocol and reproduction

`run.py` checks the selected campaign’s IWAD hash, preserves the demo header and appends the end marker. It uses `perf_counter_ns`, not the internal tic timer. Audio, screen presentation and the initial timed wipe are off. Software rendering remains enabled. Chocolate Doom uses `-noblit`; doomgeneric converts the framebuffer but has an empty `DG_DrawFrame`.

Without `--checked-classic`, Chocolate Doom and doomgeneric must report the expected number of gametics and exit with 0 or 255. That older mode does not independently check their health and exact view counts. The optional [Woof adapter](woof.py) disables the wipe and replaces the final dialog with counters. Stock Woof executes one tic before its display loop, so an initial test produced 349 views for 350 commands. That run was excluded. The adapter calls `D_Display` once after that first tic, without advancing the simulation, and checks every view's dimensions. `run.py` requires 350 gametics, 350 player views at 320×200, positive final health and exit code 0 for the reported intervals. BOOM must process every command, move, finish alive, and repeat its sampled checksum, movement count and final HP. The `--immediate` path must also report a completed frame per command. Passing these checks does not imply synchronized play.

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
```

For the four-engine comparison, also build the pinned optional reference. These commands install SDL3_net and OpenAL Soft into a temporary prefix. SDL3 is already needed by the native game.

```sh
set -e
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

unset BLOOD_THREADS
for trial in 1 2 3; do
  for map in E1M6 MAP03; do
    case "$map" in
      E1M6) wad=/path/to/freedoom1.wad ;;
      MAP03) wad=/path/to/freedoom2.wad ;;
    esac
    for mode in immediate timedemo; do
      flag=
      if [ "$mode" = immediate ]; then flag=--immediate; fi
      python3 bench/run.py $flag --level "$map" --commands 350 "$wad" ./boom \
        "$tmp/build/dg-nowipe" "$tmp/build/choc-build/src/chocolate-doom" \
        --woof "$tmp/woof-ref/build/src/woof" > "$tmp/$map-$mode-$trial.json"
    done
  done
done
```

Pool `wall_ns` by map, mode and engine before taking the median. `boom_loop_ns` is only a BOOM diagnostic. Omitting `--woof` selects the original three-engine protocol (nine samples per invocation). The historical `immediate_probe.diff` applies only to the older, three-engine tree; use the built-in `--immediate` switch for the current renderer.

## Historical runs

These runs used different gameplay code. Only compare timings across builds when the input window and the underlying simulation agree.

- **Weapon overlays, 350 commands.** [Measurements](results/m1-pro-psprite.json) for game tree `2eb660c0e01cce21152f1bb7195f87e225a66f0e`: BOOM 160.665 ms, doomgeneric 95.049 ms, Chocolate Doom 70.595 ms. [Weapon tests](results/psprite-weapons.json) matched all 15 tracked fields over 4,995 tics. [Full demo traces](results/psprite-parity.json) show matching movement for the first 207 tics on E1M6 and 407 on MAP03. The first random-index differences occur earlier, at zero-based tics 43 and 338.
- **Fixed-point movement, 700 commands.** [Engine and renderer results](motion.md).
- **Arsenal, BSP and mixer, 700 commands.** [Samples](results/m1-pro-arsenal.json): BOOM 272.445 ms, doomgeneric 166.805 ms, Chocolate Doom 107.895 ms. The mixer is not run in timedemo mode.
- **First alpha, 700 commands.** [Samples](results/m1-pro.json) for `7be435a`: BOOM 394.675 ms, doomgeneric 163.723 ms and Chocolate Doom 3.1.1 106.314 ms. This setup used Apple Clang 17, SDL3 3.4.14 and SDL2-compat 2.32.70.
- **First spatial indexing pass.** [Paired samples](results/optimization.json) against `7be435a`: E1M1 fell from 166.140 to 135.842 ms (18.2%); E1M6 fell from 398.570 to 268.688 ms (32.6%). The 128-unit grid, projection bins, 64×64 addressing and conditional tinting preserved 420 E1M1 frames and 68 initial map frames. This does not cover subsequent gameplay changes.
