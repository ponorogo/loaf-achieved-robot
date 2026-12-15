# Loaf Achieved: A Flour-Dusted Robot's First Sourdough

[![make.fun · u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)
[![rank](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/ponorogo/loaf-achieved-robot/rank.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)
[![reward](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/ponorogo/loaf-achieved-robot/reward.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)

An entry for the make.fun bounty "Loaf Achieved: A Flour-Dusted Robot's
First Sourdough". A tiny kitchen robot that has clearly lost its fight
with the flour sack — face and apron dusted white, handprints on the
wall and oven door, floury footprints, a fallen rolling pin, chef hat
knocked sideways — proudly hoists a hilariously lopsided sourdough on a
steeply tilted board: flour skid marks show where it slid, and a long
neck of dough droops far past the edge, dripping crumbs the cat is
reaching up to catch. A victory flag is planted in the crust, a
self-awarded gold medal is pinned to the apron, one glowing eye squints
with pride, and its knees wobble under the weight.

`main.py` is pure standard library: a hand-rolled supersampling
rasterizer (scanline polygon fill, ellipse spans, capsule strokes,
Catmull-Rom blobs) draws the scene at 2048x2048, box-downsamples to
1024x1024, and writes the PNG with a small zlib/struct encoder. No
dependencies, no network, fully deterministic.

## Run

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
# writes out/entry.png (1024x1024, well under 1 MiB)
```

Without `MAKEFUN_OUTPUT_DIR`, the program writes to `/output/entry.png`.

## License

MIT — see `LICENSE`.
