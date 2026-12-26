# Building

You need Python 3, a C compiler and vasm (68000, Motorola syntax):

```
git clone https://github.com/MarkyTurtle/vasm-mirror.git vasm
cd vasm
make CPU=m68k SYNTAX=mot
sudo cp vasmm68k_mot /usr/local/bin/
```

Then, in this repo:

```
pip install -r requirements.txt
./build.sh
```

That makes `build/SpriteScaler.adf`. `./build.sh keep` also copies it to `disk/image/`, the copy in the repo. Do that
when a version is worth keeping, not for every build. GitHub builds the disk on every push, as a download.

| Check | Meaning |
|---|---|
| drawing | `draw_image` and `clear_drawn` run on an emulated 68000 with a model of the blitter. 1,080 images, many hanging off the edges, compared pixel by pixel; nothing written outside the screen |
| disk | Boot block, block checksums, and both files read back from the raw sectors |

## Adding an image

1. Save it in `assets/` as an indexed PNG with the same 16-colour palette as the others. Up to 304 x 255.
2. Add its name to `IMAGES` in `tools/make_ladder.py`.
3. Add `name_gfx: incbin "name.gfx"` to the `images` section of `src/main.s` and to `tests/draw_harness.s`.
4. Use it in the `objects` list in `src/main.s`.
