# Design

Costs below are DMA slots: a PAL frame has about 71,000, of which a 4-plane screen takes 20,480. They are worked out from
blit sizes, not measured, and leave out the CPU's time to set each blit up (more important for small images).

## The ladder

Scaling a 64 x 64 image with the blitter costs about 22,000 slots; drawing the result costs about 4,000. So scaling does
not belong in the frame loop. `tools/make_ladder.py` makes 25 sizes of each master, 8 to each halving, from full size down
to one eighth. Neighbouring sizes differ by 9%. The whole set takes seven to eight times the memory of the full size alone.

| Image | All sizes, with masks |
|---|---|
| rock, 96 x 64 | 42,896 |
| tree, 64 x 96 | 44,928 |
| tower, 48 x 96 | 35,392 |

Each size has a 32-byte entry (`LADDER_ENTRY` in `src/scaler.i`) holding pointers, dimensions and the hot spot. One table,
indexed by distance, gives both the entry to use and the multiplier for the position, so an object costs two multiplies to
place.

Making sizes on the PC also allows a better picture than dropping lines: each pixel takes the commonest colour under it.

## Drawing

The screen and the images are interleaved, and the mask is repeated for each plane, so an image is one blit whatever its
height: `D = A ? B : C` with A the mask, B the image, C and D the screen (minterm `$CA`), four slots a word.

| Image | Slots | Of a frame |
|---|---|---|
| 32 x 32 | 1,536 | 2% |
| 64 x 64 | 5,120 | 7% |
| 128 x 128 | 18,432 | 26% |
| 256 x 256 | 69,632 | 98% |

Blits are one word wider than the image to catch the bits shifted out. Clipping is by whole words. Two details matter:

* The screen has one spare word at the left of each row. An image hanging off the left starts there, so the first visible
  word gets the right bits shifted in.
* An image cut at the right ends on a word of real picture. Its low bits would be shifted into the next row, so the last
  word mask drops them.

The sky and ground are colour 0, changed by the copper, so an empty screen is all zeros. Each buffer keeps a list of the
rectangles drawn in it, and only those are cleared: a full clear would take 58% of a frame.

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
all four, plus one to update it: about 19% more than now, and 14% of a frame to clear a full-screen covered plane. It also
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
