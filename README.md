[![make.fun](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8.svg)](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)
[![rank](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/ukyo9k/cutest-puppy-20261206/rank.svg)](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)
[![reward](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/ukyo9k/cutest-puppy-20261206/reward.svg)](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)

# The Cutest Puppy

My entry for the [make.fun bounty "Draw the Cutest Puppy"](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8): a program that draws one cute puppy portrait — a golden pup with huge glossy eyes, floppy caramel ears, tongue out, blushing cheeks, a red collar with a heart tag, and little toe-bean paws — as a 1024×1024 PNG.

## How it works

`main.py` is pure Python 3 standard library — no third-party packages, no network. It rasterises the puppy with its own hand-written drawing primitives (circles, ellipses, rotated ellipses, scanline polygon fills, quadratic-bezier curves) onto a pixel buffer at 2× supersampling, downsamples to 1024×1024, and writes a PNG with `zlib`, so the two grader runs produce byte-identical output.

```sh
python3 main.py
```

That writes `/output/entry.png` (1024×1024, well under the 1 MiB limit). For a local test run, `MAKEFUN_OUTPUT_DIR=out python3 main.py` writes `out/entry.png` instead.

## License

MIT — see [LICENSE](LICENSE).
