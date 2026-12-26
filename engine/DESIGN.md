# Design

Costs below are DMA slots: a PAL frame has about 71,000, of which the display takes about 22,700
(3 planes everywhere, 2 more for the floor). They are worked out from
blit sizes, not measured, and leave out the CPU's time to set each blit up (more important for small images).

## The ladder

Scaling a 64 x 64 image with the blitter costs about 18,000 slots; drawing the result costs about 3,100. So scaling does
not belong in the frame loop. `engine/tools/make_ladder.py` makes 25 sizes of each master, 8 to each halving, from full size down
to one eighth. Neighbouring sizes differ by 9%. The whole set takes seven to eight times the memory of the full size alone.

| Image | All sizes, with masks |
|---|---|
| rock, 96 x 64 | 32,172 |
| tree, 64 x 96 | 33,696 |
| tower, 48 x 96 | 26,544 |

Each size has a 32-byte entry (`LADDER_ENTRY` in `src/engine.i`) holding pointers, dimensions and the hot spot. One table,
indexed by distance, gives both the entry to use and the multiplier for the position, so an object costs two multiplies to
place, and a third to follow a bend in the road.

Making sizes on the PC also allows a better picture than dropping lines: each pixel takes the commonest colour under it.

## Drawing

The screen and the images are interleaved, and the mask is repeated for each plane, so an image is one blit whatever its
height: `D = A ? B : C` with A the mask, B the image, C and D the screen (minterm `$CA`), four slots a word.

| Image | Slots | Of a frame |
|---|---|---|
| 32 x 32 | 1,152 | 2% |
| 64 x 64 | 3,840 | 5% |
| 128 x 128 | 13,824 | 19% |
| 256 x 256 | 52,224 | 74% |

Blits are one word wider than the image to catch the bits shifted out. Clipping is by whole words. Two details matter:

* The screen has one spare word at the left of each row. An image hanging off the left starts there, so the first visible
  word gets the right bits shifted in.
* An image cut at the right ends on a word of real picture. Its low bits would be shifted into the next row, so the last
  word mask drops them.

The sky and ground are colour 0, changed by the copper, so an empty screen is all zeros. Each buffer keeps a list of the
rectangles drawn in it, and only those are cleared: a full clear would take 43% of a frame.

## The screen: dual playfield

| | Planes | Colours |
|---|---|---|
| Front playfield: objects | 3 | 1-7, and 0 transparent |
| Back playfield: floor, from the horizon down | 2 | 9-11, and the background (0) |
| Sky | none | The background, changed by the copper |
| Hardware sprites: text | none | 17-31 |

Compared with one 4-plane screen, objects lose half their colours but cost a quarter less to draw and to store, and the
display takes about the same time, because the floor's planes are only fetched where there is floor. Above the horizon the
screen is an ordinary 3-plane one.

There are two copper lists, one for each screen buffer, swapped in the vertical blank.

## The floor

Four colours and the copper. A floor is a bitmap 1,024 pixels wide with one row for each screen line, already in perspective. It
is drawn once, by `make_floor.py`, and never changes. On each line the copper sets:

* the modulo and `BPLCON1`, which choose the part of the row that is seen: steering and bends
* the background and two of the floor's colours, swapped every 128 of distance: movement. On the road this makes the grass
  stripes, the kerbs and the dashes; on the checkerboard it makes the checks

The road and the checkerboard use the same code. They differ in the bitmap, the colours, and that the checkerboard repeats
sideways, so it goes on for ever. Bands blend into the haze near the horizon, where they are less than a line deep and would
flicker.

At distance z the road's centre moves by `bend * z / 65536` pixels. Objects use the same sum, so they stay beside the road.

Setting up 156 lines takes at most 41,700 cycles: 29% of the CPU's time in a frame, the largest single cost. It runs while the
blitter is clearing.

## Text and score

`hud.s` uses six hardware sprites, 12 characters across, three times down the screen: top (two rows, half at each side), middle
(five rows: titles, messages, a score table) and bottom. They cost the blitter nothing and need no clearing. Only characters that
change are drawn.

The other two sprites are lost because scrolling the floor needs one more word fetched at the left of each line, in their place.
More width would take the copper moving the sprites part of the way along each line, or a screen without the floor.

## Hidden images (next)

The blitter processes every word it is given, so a screen mask on its own saves nothing. The saving is in blits not made:

1. Near to far, on the CPU: look each image up in a grid of 16 x 16 cells, 20 across, one longword per band of 16 lines. If
   every cell it touches is covered, drop it. Rows and columns hidden along one side can be trimmed off.
2. An image that stays marks only the cells that lie wholly inside its largest solid rectangle. The ladder tool already
   stores that rectangle for every size.
3. Far to near: draw what is left as now.

This suits any background and needs no extra bitplane.

### The alternative: drawing near to far

With one plane recording what is covered, `D = C | (A & ~B)` (A image, B covered, C screen; minterm `$BA`) draws only where
nothing nearer has been. It needs no image mask, but takes one blit per plane, because one row of the covered plane serves
all three, plus one to update it: about 25% more than now, and 14% of a frame to clear a full-screen covered plane. It also
needs an empty screen to start from. Worth measuring, but it only wins with heavy partial overlap.

## Structures

A list of parts, each an image and an offset, with the offsets worked out on the PC for every ladder step. All parts use the
same step. They overlap by about a tenth, so that rounding never opens a gap. Solid inner parts hide a lot, which is what the
culling needs.

## Rotation

About the line of sight only. Positions are rotated exactly. Images come at 16 angles, but all sizes at all angles would be
sixteen times the memory, so they are made when needed and kept in the run-time cache. Round things can stay upright.

## Making sizes at run time

One axis at a time: rows first (copy bands, dropping a line between them), then columns (copy strips, dropping a column
between them). 64 to 52 pixels is about 26 blits that way, against 169 for tiles between every dropped line and column. A
small budget per frame, and the nearest ready size until the right one is done.
