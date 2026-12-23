# Fixed-point movement and renderer optimization

Historical native runs on an Apple M1 Pro, macOS 26.3, Blood 0.0.19 `--release --opt 3`, Freedoom 0.13.0. Wall time includes startup and shutdown, without frame capture. See the [current benchmarks](README.md) for the shorter live input window.

## Engine comparison

These builds processed 700 commands from the start of DEMO1 on E1M6. After warmup, the medians of nine launches were BOOM 239.709 ms, doomgeneric 165.941 ms and Chocolate Doom 108.139 ms. [Raw measurements](results/m1-pro-motion.json). The player survived all 700 tics in this BOOM build. The simulations diverge, so these numbers compare programs on the same input rather than languages. To reproduce them use the corresponding historical binaries and `run.py --commands 700`.

## Renderer-only comparison

Both builds used the same physics. The baseline was Git tree `876a4eceff3e96f99b91d6ed1e6ca039c80ad380`. The optimized build avoids per-pixel division when copying unscaled patches and computes the power-of-two wall mask once per column. Texture coordinate evaluation order remains unchanged.

One warmup per executable and 12 pairs of alternating launches gave these [median wall times](results/render-pairs.json):

- E1M1, 420 frames: 134.988 → 122.315 ms, a 9.39% reduction.
- E1M6, 700 commands: 255.963 → 240.288 ms, a 6.12% reduction.

```sh
python3 bench/render-pairs.py /path/to/before /path/to/after /path/to/freedoom1.wad --commands 700
```

The script compares the sampled checksum and final counters. Separate comparisons confirmed byte-identical E1M1 frames and PCM for the entire 420-frame run, plus the first frame of all 68 maps across both IWADs. That establishes agreement between these BOOM versions for those inputs, not pixel parity with DOOM.
