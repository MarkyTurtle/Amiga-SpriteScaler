# Amiga sprite scaler

A fast scaled-sprite engine for the Amiga 500 and up, for a demo or game. Speed matters more than accuracy: every size
of every image is made in advance, and each frame only picks sizes and draws them with the blitter.

`disk/image/SpriteScaler.adf` is a bootable disk with the current demo. Press the left mouse button to leave it. The
numbers at the top left are fiftieths of a second per update (1 = 50 frames a second) and images drawn.

![The demo](docs/demo.png)

* [BUILDING.md](BUILDING.md): how to build it, and how to add an image
* [docs/DESIGN.md](docs/DESIGN.md): how it works, what it costs, and the plan for the parts not written yet
* [TODO.md](TODO.md): what is next, and what has not been tested

## What is where

| | |
|---|---|
| `assets/` | Master images: indexed PNGs, 16 shared colours, colour 0 transparent. Placeholders for now |
| `src/main.s` | The program: main loop, scene data, copper list, memory sections |
| `src/draw.s` | Drawing and clearing with the blitter |
| `src/scene.s` | Moving, depth sorting, choosing sizes |
| `src/display.s` | Copper, double buffering, vertical blank |
| `src/startup.s` | Taking over from AmigaDOS and handing back |
| `src/readout.s` | The two numbers |
| `src/cull.s`, `cache.s`, `compose.s`, `rotate.s` | Placeholders: each says what will go there |
| `tools/make_ladder.py` | Makes every size, the masks and the lookup tables |
| `tests/test_draw.py` | Checks every pixel the drawing code produces |
| `disk/files/` | What goes on the disk besides the program |
| `disk/image/` | The disk image kept in the repo |
