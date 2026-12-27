# Design

Costs below are DMA slots: a PAL frame has about 71,000, of which the display takes about 25,200
(3 planes everywhere, 2 more from line 41 down). They are worked out from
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
place, and two more to follow the road. Images are never drawn larger than their master, but objects keep moving outwards for a
while after they reach full size, until they are off the screen.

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

A blit is one word wider than the image when bits of the picture are shifted out of its last word, which is about half the time. Clipping is by whole words. Two details matter:

* The screen has one spare word at the left of each row. An image hanging off the left starts there, so the first visible
  word gets the right bits shifted in.
* An image cut at the right ends on a word of real picture. Its low bits would be shifted into the next row, so the last
  word mask drops them.

The sky and ground are colour 0, changed by the copper, so an empty screen is all zeros. Each buffer keeps a list of the
rectangles drawn in it, and only those are cleared: a full clear would take 43% of a frame.

Clearing runs from the blitter's interrupt: each time a rectangle is done, the interrupt starts the next. Meanwhile the CPU works out
the player, the floor and the objects, and waits only for what is left before it draws.

## The screen: dual playfield

| | Planes | Colours |
|---|---|---|
| Front playfield: objects | 3 | 1-7, and 0 transparent |
| Back playfield: backdrop and floor, from line 41 down | 2 | 9-11, and the background (0) |
| Sky | none | The background, changed by the copper |
| Hardware sprites: player and text | none | 17-31 |

Compared with one 4-plane screen, objects lose half their colours but cost a quarter less to draw and to store, and the
display takes about the same time, because the floor's planes are only fetched below line 41, the top of the backdrop
at its highest. Above that the screen is an ordinary 3-plane one.

A game may put a road's horizon and camera somewhere else, with `HORIZON` and `ROAD_HEIGHT` in its `game.cfg`. The racer's are lower
than the usual ones, for a view from behind the bike. A lower horizon also makes the road's bitmap shorter, and its sums quicker.

There are three screen buffers, each with its copper list: one is shown, one is being drawn, and one is ready and waits for its turn. A
frame that takes a little too long is then made up for by the quick ones before it. Every frame starts with a fourth, short list,
which waits for line $1C and then goes to the one the vertical blank's interrupt has chosen, through `COP2LC`. The CPU never restarts the
copper itself: on the original chips a write to `COPJMP1` while the blitter is working can send the blit to a wrong address, and
that did overwrite the program once.

## The floor

A floor is a bitmap 1,024 pixels wide with a row for each distance, already in perspective. It is drawn once, on the PC, and never
changes. On each line the copper sets the modulo and `BPLCON1`, which between them choose a row and the part of it that is seen.
Moving to the side is a different part of the same row; everything else is a different choice of rows or colours.

Colours fade into the haze over the 36 furthest rows. Nearer than that they do not depend on the row, so the copper list only
needs them rewritten where they have changed. The road's near rows are worked out four at a time: shift and bend are straight lines
within four rows, to a fraction of a pixel, so one multiplication does for the four.

### The road (`floor.s`)

| | How |
|---|---|
| Moving forward | Each distance has two rows, for even and odd bands: swap between them every 128 of distance |
| Bends | Move sideways within the row by `bend * z / 65536` pixels |
| Hills | Move the ground at line u to line `u + hill / u` |

The hill formula gives a hill of constant curve, as the bends are. A positive hill has a brow: the lines above it show sky, and
objects beyond it are cut off at its edge. A negative one bends the ground up towards the sky. Which row each line shows is
worked out on the PC for 51 hills, so hills cost nothing extra per line. The game changes `hill` gradually, as it does `bend`.

In the racer both come from `games/racer/track.s`: a list of sections, each with a length, a bend and a hill. A section starts
with the shape of the one before and reaches its own over the first 2,048 of distance. The shape depends on the distance along
the track and nothing else, so it is the same at any speed and any frame rate, and stands still when the car does.

Objects use the same sums as the ground, so they stay beside the road and on it. The camera is always at the same height,
`ROAD_HEIGHT` (in `engine.i` and `make_floor.py`), as the bitmap is drawn for it.

### The checkerboard (`checker.s`)

| | How |
|---|---|
| Height | From higher up, line n below the horizon shows a row further away: `n * 130 / height` |
| Horizon | Start further up or down the screen |
| Checks, moving forward | Strips of light and dark run to the horizon. Each band of 128 across them has its own two shades |

It is always flat and straight, so both the row and the sideways shift go up by the same amount from line to line. That makes it
much cheaper than the road. It repeats sideways for ever.

As in Space Harrier, light strips stay light and dark ones dark. What changes from band to band is the shades: strong ones in one,
softer ones between them in the next. `CHECKER_STAGES` in `make_floor.py` has the pairs for each stage, and a stage can have 1,
2, 4 or 8 of them. A game changes stage by changing `fl_colours`.

The bands travel with the ground. As the camera moves, each slides down the screen, and only the lines it has just reached are
given new colours, so more shades cost nothing extra.

The bitmap is good for heights from `LOWEST_CHECKER` up. In the shooter the camera goes down to half of that, and at the true scale the
checks there would be 166 pixels wide at the bottom of the screen. So the floor has a view of its own (`floor_view`): height,
sideways position and speed are all multiplied by the same amount, 2 on the ground and falling to 1 at the top. The checks are then half
the size low down, and still move with the trees that stand on them. The bitmap needs half as many rows, too.

### Cost

With the backdrop, at most 37% of the CPU's time in a frame for the road, and 26% for the checkerboard. The road is the largest single cost.

## The backdrop (`backdrop.s`)

Mountains and clouds, in the floor's two planes, which have nothing else to show above the horizon. A strip 48 lines high and 512
pixels round, after which it repeats. It has three colours, but they can be different on every line, so the clouds at the top and
the mountains at the bottom each have their own three, and the mountains fade into the haze at their foot.

There are no blits, and while the horizon stays where it is the CPU only has the sideways position to change: 48 words. When the
horizon moves, so do the strip and its colours. Over the brow of a hill the backdrop sinks with the road; a climb hides it.

In the racer it turns with the road: `track.s` adds up the bend over the distance, so the mountains are in the same place each
time a point on the track is reached. In the shooter it moves a quarter as far as the ground does.

The pictures are drawn by `engine/tools/make_backdrop.py`: `alps`, `crags` and four more for the racer's stages. A game's `game.cfg` names the one it uses.

## Hardware sprites: the player and the text

Six of the eight sprites are free. The other two are lost because scrolling the floor needs one more word fetched at the left of
each line, in their place. The six are used twice on the way down the screen.

**The HUD** (`hud.s`) has the top 33 lines: 12 characters across, in three rows, half at each side. Only characters that change
are drawn.

**The player** (`player.s`) has the rest: the sprites are joined in three attached pairs, 48 pixels wide in 15 colours. The copper
makes the change on line 34, giving each sprite a pointer, a position and a control word, and all of them other colours: 39 moves,
in the gap above the backdrop. Showing another frame is only a change of pointers, so nothing is copied or blitted, and nothing
has to be cleared or sorted. Another palette costs nothing either: the racer's brake light, the tread that moves as its wheel
turns, and the flicker of the pilot's jets are all palettes. The parts that change have palette numbers of their own (`tag`
in `render.py`).

The racer has 25 frames: 9 from one lean to the other, and 16 for crashes. The shooter has 75: 7 of banking and 8 of running, from each of five
viewpoints. The pilot always heads for the vanishing point, so he is seen from his right at the left of the screen and
from his left at the right. That takes 117,000 bytes, and no time.

The smoke from the back tyre in a sharp bend (`games/racer/smoke.s`) is two overlays, which take turns.

In a crash (`games/racer/crash.s`) the rider parts from the bike. He has the sprites to himself, and the bike is an overlay, as are the
dust and his shadow: images at one size only, drawn with the blitter over the scene (`overlays` in `engine.s`). Overlays have the
scenery's seven colours, one of which is a red for the bike.

The racer's rivals (`games/racer/rivals.s`) are ordinary objects, drawn with the blitter. They come level with the player, much nearer
than the scenery is ever looked at, so they have five sizes beyond the usual largest (`le_closer`). An object with no image is left
out, which is how a rival behind the player or too far ahead is hidden.

The other way to use them would be side by side: 96 pixels wide, but 3 colours, which the copper could change on each line. That
would suit something wide, such as a car. For a figure 48 is enough, and 15 colours anywhere are better than 3 a line.

While there is no player the copper gives the sprites the HUD's middle panel instead: five rows for titles, messages and tables.

`make_sprites.py` turns `player.png` (frames 48 wide, side by side, 16 colours) into sprite data. The pictures come from each game's
`make_player.py`, which builds the figure from 3D shapes that flow into one another, and renders it in each pose with light, shadow and shine
(`engine/tools/render.py`). All the frames then share the 15 colours that suit them best.

## Starting up, and memory

The disks have no file system. The boot block (`boot.s`, from the IK+ project) finds the drive it was started from and the memory
fitted, takes the machine from Kickstart, and loads the game with the
[4489_byteloader](https://github.com/MarkyTurtle/4489_byteloader): any number of bytes, from anywhere on the disk, to any
address. After that nothing of the system is left, and the game has all of memory from `$400` up.

The source is still written in sections. `link.py` puts them at fixed addresses, so the game needs no relocating. The build prints
the memory map:

| | Memory | Free in 512K |
|---|---|---|
| Racer | 499K | 24K |
| Shooter | 448K | 75K |

(K = 1,000 bytes. The loader needs the top 16K, `$7C000`-`$7FFFF`, only while loading.)

`boot_info` in `startup.s` tells the game which drive to use for loading more and for saves, how much chip memory there is, and
where the largest piece of any other memory is. Nothing uses that yet: it is for the run-time cache. The disk's file table can
hold 31 files, so levels can be separate files.

Loading takes about 20 seconds for the racer, and longer for the shooter: the byteloader waits for the start of each track, so a track takes up to two turns of the disk.

## Sound (`music.s`)

The vertical blank's interrupt plays the music, so it keeps time when the game drops a frame. A sound channel must be off for a moment before
it can start a new sample. The interrupt turns it off, and the copper turns it on again 28 lines down, in the list that starts every frame, so
nobody waits. The game's own sounds (`games/racer/sound.s`) are short waves that loop for ever, of which only pitch and volume change.
They need no such care, and little memory: the engine is 128 bytes.

## Loading during the game (`disk.s`)

A set holds more than it seems to. Something beside the road goes through its largest sizes in a few frames, so there two or three steps share
one image, which halves the memory. That makes room for two lots of scenery in each stage, which change over half way without
loading anything, and for second pictures of what moves: windmill sails, casino lamps, cheering people. The first set also has the start banner and
lights, and the last the finish banner, podium, cup and fireworks (`games/racer/ceremony.s`), and frames for the player's sprites.

The racer has six stages and a finish, each with up to 84K of colours, horizon and scenery, and memory for one. The next is loaded over the last around the
checkpoint, while nothing stands beside the road (`games/racer/stages.s`). The disk hardware reads whole tracks into the boot block's old buffer
without the CPU, and three sectors are decoded in each frame, at most a third of its time. There is that much to spare, as there is no scenery to
draw. It takes about five seconds. The bike never waits: until everything has arrived there is just nothing beside the road.

The colours and the horizon come first. The changeover is in four steps that were worked out by `make_stages.py`: the backdrop's colours go
to those of the sky behind it, the picture is changed while it cannot be seen, and the new one appears. All images use seven colours
in the same roles (`make_scenery.py`), so the rivals and the wreck suit every stage's palette.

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
