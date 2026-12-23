# BOOM · DOOM in Blood

**[Play in your browser](https://pank-su.github.io/boom/)** · [Watch 12 seconds of gameplay](media/boom.mp4) · [Read the benchmarks](bench/README.md)

**Astra built this port**: the Blood engine, SDL3 and WebAssembly versions, browser controls, tests, benchmarks, gameplay capture and documentation. The starting point was the [doomgeneric source](https://github.com/ozkl/doomgeneric/tree/e257a09527062bfb986b6e5e0780839b6cbd5b71). The gameplay code was rewritten in Blood, without a source translator, embedded emulator or linked C engine.

[![A pistol shot during a recorded run on E1M1 in Freedoom: Phase 1](media/preview.png)](https://pank-su.github.io/boom/)

BOOM is a playable single-player alpha. It runs both Freedoom campaigns but does not yet reproduce every DOOM rule. It is unrelated to TeamTNT’s Boom and does not implement Boom extensions.

## Native rendering

With ThinLTO enabled for all six engines on an eight-core Apple M1 Pro, BOOM had the lowest median process time on all four live replay inputs. It also had the lowest pooled median between completed views. Three inputs showed a clear lead. Short MAP03 was close: BOOM took 0.54% less time across 108 rounds, but Chocolate Doom won the separate repeat by 0.36%. [Full measurements and limitations](bench/README.md). These are headless tests, not display FPS, gameplay parity or a universal ranking.

SDL3 play and `immediate` use the same [scoped workers](src/native/worker.blood). The caller and up to four workers draw disjoint bands and join before the next game tic. With five lanes, the previous frame’s render times determine how many columns each lane draws next. Offline playback and recording render up to 16 snapshots in parallel and consume them in order. Game logic and random draws stay sequential. The browser uses a single viewport without a worker pool.

## Play

Select a campaign, map and skill, then press **Start game**. Each campaign downloads about 10 MB on first use. Your browser runs the simulation, software renderer and mixer locally. No account, plugin or commercial game data is required.

| Action | Browser | Native |
|---|---|---|
| Move / run | WASD / Shift | WASD / Shift |
| Turn | ← → or click the screen to capture the mouse | ← → or mouse |
| Shoot | Space, Ctrl or left click | Ctrl or left click |
| Use a door or switch | E | E or Space |
| Choose a weapon | 1–9 | 1–9 |
| Automap / zoom | Tab / − and = | Tab / − and = |
| Pause / restart map | P or Esc / R | P or Esc / R |
| Audio | Sound button | M toggles music |

On touchscreens use the movement buttons, drag across the screen to turn, and tap **Fire** or **Use**. Pick up weapons before switching. The native menu uses the arrow keys and Enter. Native F6 replaces `boom-save.json` in the working directory. F9 loads it for the same map and IWAD. These version 7 JSON snapshots are not vanilla `.dsg` files. Use your own saves in a writable directory. The web player does not persist progress across reloads.

## Build the native version

Tested on Apple Silicon with macOS 26.3, Xcode Command Line Tools, [Blood 0.0.19](https://github.com/anomalyco/blood/releases/tag/v0.0.19) and SDL3. Put `blood` on PATH or set `BLOOD` to its absolute path. The window driver expects the 64-bit SDL3 ABI. The Homebrew SDL3 library may require a newer macOS than the compiler’s deployment target.

```sh
brew install sdl3 pkg-config
git clone https://github.com/pank-su/boom.git
cd boom
sh build.sh
./boom /path/to/freedoom1.wad E1M1
./boom /path/to/freedoom2.wad MAP01
```

Extract [Freedoom 0.13.0](https://github.com/freedoom/freedoom/releases/tag/v0.13.0) and substitute either IWAD path. With no map argument, BOOM chooses E1M1 or MAP01. Only use trusted classic IWADs. Native BOOM memory-maps the file: do not modify or truncate it while the game is running. Keep output files separate from the IWAD. The loader is not designed for hostile input. Commercial IWADs are untested. No IWAD is tracked in Git.

## Build the web version

Use Blood 0.0.19, a Clang build with the WebAssembly target, `wasm-ld`, Binaryen 132 (`wasm-opt`), Python 3 and Node.js. The [Pages workflow](.github/workflows/pages.yml) specifies tool versions and download checksums. On macOS use upstream LLVM for the web build, not Apple Clang. Set compiler overrides **only for the web command** so that SDL builds keep using the system compiler.

```sh
curl -fL https://github.com/freedoom/freedoom/releases/download/v0.13.0/freedoom-0.13.0.zip -o freedoom-0.13.0.zip
BLOOD_CC=/path/to/clang BLOOD_WASM_LD=/path/to/wasm-ld sh web/build.sh freedoom-0.13.0.zip
python3 -m http.server 8080 --bind 127.0.0.1 --directory site
```

Open [localhost:8080](http://localhost:8080/). Use HTTPS for remote hosting. The game needs WebAssembly SIMD, Web Crypto and gzip decompression. The build verifies the original archive and both IWADs, packages the data with its license and credits, and tests the compiled module in Node. It starts all 68 maps and exercises movement, audio and restart in each campaign. Starting a map does not prove that it can be finished.

The [browser driver](web/driver/browser.blood) replaces SDL in a temporary Blood package. It runs the same `step`, `draw` and `sound_frame` functions as the native build. Binaryen Asyncify suspends the loop at one `extern service` call per frame. The [host](web/public/engine.mjs) returns input and borrows pixel and audio buffers until the next tic. JavaScript handles Canvas, Web Audio and the device controls.

## Project layout

The native package reads `src/`. The web build combines only `src/engine/` with the browser driver. Both targets use the same `doomport` namespace and gameplay code.

| Directory | Contents |
|---|---|
| [src/engine/world](src/engine/world) | WAD files, levels, spawning, sector lights and special actions |
| [src/engine/game](src/engine/game) | Player state, the 35 Hz tick and deterministic randomness |
| [src/engine/physics](src/engine/physics) | Movement, collision grids, BLOCKMAP and wall sliding |
| [src/engine/actors](src/engine/actors) | Monster perception, movement and AI timers |
| [src/engine/combat](src/engine/combat) | Weapons, ammo, firing states, projectiles and damage |
| [src/engine/render](src/engine/render) | Texture loading, software renderer, HUD and automap |
| [src/engine/audio](src/engine/audio) | Music parser, synthesizer and effects mixer |
| [src/native](src/native) | Native entry point, SDL3, keyboard input, demos and saves |
| [src/tests](src/tests) | Blood unit and regression tests, run with `blood test` |
| [web/driver](web/driver) · [web/public](web/public) | WebAssembly entry point and manifest, browser UI and host code |
| [bench](bench) · [bench/results](bench/results) | Benchmark and reference tools, Python tests and recorded measurements |
| [tools](tools) · [media](media) | SDL smoke test, video recorder, gameplay capture and credits |

## Engine notes

- **Maps and art.** [`wad.blood`](src/engine/world/wad.blood) looks up lumps from the end of the directory. [`level.blood`](src/engine/world/level.blood) loads the classic map, BSP, sectors and actors. [`art.blood`](src/engine/render/art.blood) reserves texture IDs in directory order but assembles only the composites a level uses. This keeps snapshot IDs stable. The renderer follows rays through vertically clipped portals rather than drawing the original BSP traversal. It renders 320×200 pixels for a 4:3 display.
- **Movement.** [`motion.blood`](src/engine/physics/motion.blood), [`move_player.blood`](src/engine/physics/move_player.blood) and [`slide.blood`](src/engine/physics/slide.blood) handle 16.16 momentum, friction, falls, steps and three-ray wall sliding. The original BLOCKMAP preserves line order for sliding. A conservative 128-unit grid provides spatial queries and a fallback.
- **Gameplay.** A tic is 1/35 second. Sector effects include lights, damaging floors, secrets, locked doors, lifts, teleports and some walk triggers. [`thinker.blood`](src/engine/actors/thinker.blood) and [`chase.blood`](src/engine/actors/chase.blood) handle individual timers, REJECT, sound propagation, pursuit and attacks. Weapons have separate animation and flash states. Ammo is charged on the firing action, not the initial keypress.
- **Audio.** The mixer produces 630 mono samples per tic at 22,050 Hz. It mixes eight DMX effects channels with a 32-voice synthesizer for MUS and MIDI 0/1. This is not an OPL emulator or a General MIDI sound bank.
- **Blood.** `needs` and `provide` mark platform effects. `defer` releases SDL handles. Owned vectors hold game state, borrowed slices cross the platform boundary and `Option<Command>` signals the end of a demo. `@derive(std.Json)` drives snapshot serialization. Restoration validates the original actor slots, including removed actors, before changing live state.

### Compatibility limits

Full demos diverge in random draws, attacks, weapon selection and movement. Aiming, spread, damage, projectiles, sight checks, monster behavior, boss actions, animations, masked walls, moving sectors, traps, flash lighting and some skill rules are incomplete. The port lacks full episode menus, intermission statistics, multiplayer, PWAD support and extended map formats. Frames after death are not evidence of active simulation.

## Compare against doomgeneric

Use Python 3.9+ and the pinned doomgeneric revision above. The oracle build directory must be new and outside the source tree. The instrumented C engine is separate from BOOM and is never used for timing.

```sh
python3 bench/oracle.py /path/to/doomgeneric/doomgeneric /path/to/new-oracle-build
python3 bench/weapons.py ./boom /path/to/new-oracle-build/oracle /path/to/freedoom2.wad
for skill in 1 2 3 4 5; do
  python3 bench/starts.py ./boom /path/to/new-oracle-build/oracle /path/to/freedoom1.wad /path/to/freedoom2.wad --skill "$skill" || exit 1
  python3 bench/starts.py ./boom /path/to/new-oracle-build/oracle /path/to/freedoom1.wad /path/to/freedoom2.wad --skill "$skill" --idle || exit 1
done
python3 bench/parity.py ./boom /path/to/new-oracle-build/oracle /path/to/freedoom1.wad /path/to/freedoom2.wad
```

- `starts.py` checks ordered actor and sector records, counts and the random index immediately after `P_SpawnSpecials`. `--idle` advances both engines by one zero-input tic. The matrix covers 68 maps, five skills and both checkpoints. Neither checkpoint establishes later synchronization.
- `weapons.py` runs tap, hold and switch tests for all nine weapons on MAP03 without monsters. Temporary copies place seven pickups near the spawn. The original file is untouched. All 15 tracked weapon fields matched over 27 scenarios of 185 tics each. This does not test hits, damage, enemy behavior, pixels or sound.
- `parity.py` runs both DEMO1 recordings with and without monsters. `first_differences` lists the zero-based tic, reference value and port value. `null` means that field matched throughout. `motion_prefix` covers position, momentum, angle and floor height. A completed comparison is not necessarily a match. Only single-player 1.9 short-tic recordings without fast or respawn are supported.

## Verify and record

```sh
python3 -B -m unittest discover -s bench -p 'test_*.py'
sh tools/smoke.sh /path/to/freedoom1.wad
python3 bench/check_maps.py ./boom /path/to/freedoom1.wad /path/to/freedoom2.wad
./boom /path/to/freedoom1.wad E1M1 bench
python3 tools/record.py ./boom /path/to/freedoom1.wad media/boom.mp4
```

`build.sh` runs tests, type checking, lint and the native ThinLTO release build. `tools/smoke.sh` checks 35 frames and an audio stream on SDL dummy devices. `check_maps.py` checks the first frame of each map. Run `savetest` in an empty directory; it refuses to replace an existing save.

The [E1M1 video](media/boom.mp4) comes from game tree `2eb660c0e01cce21152f1bb7195f87e225a66f0e`. The texture optimization preserved all 420 frames and the PCM stream byte for byte. `tools/record.py` uses FFmpeg to package a new run and overwrites the output video. Neither Python nor FFmpeg is required for native play.

## Credits and license

BOOM code: [GPL-2.0-or-later](LICENSE). Based on DOOM © 1993–1996 id Software, Inc., Chocolate Doom © 2005–2014 Simon Howard, and doomgeneric by ozkl and contributors. Astra’s work covers this port and its tooling, not the original engine or game data.

Levels, graphics, sound and music in the web build and recording: [Freedoom](https://freedoom.github.io/) · [license](media/FREEDOOM-COPYING.txt) · [contributors](media/FREEDOOM-CREDITS.txt) · [music credits](media/FREEDOOM-MUSIC.txt).
