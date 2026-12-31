# Design

The reasons, the sums and the costs. For a tour of all the parts see [HOW-IT-WORKS.md](../HOW-IT-WORKS.md).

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

Steps that share a picture (`SHARED`) save half of the memory, but are jumps of up to 30%. `draw_tiled` cuts such a picture into up to 3 x 2 tiles (3 x 4 on a fast machine) at whole words of the picture, and places each for the exact scale. That takes the CPU 5,000
cycles, against 700 for one blit, and the blitter about as long as before, as the thing is smaller than its picture. An A500 with 512K would drop 370 more frames in a race for it, so `tiles_update` allows it only if no update of the last second has been without a picture in reserve: that costs about 80.

With spare chip memory `finer.s` in the racer makes the missing sizes. Two lines or columns beside each other are left out at a time, so that a checkerboard of two colours stays one. In size order of the jumps they take away, 48K is enough for all but the two largest steps of most things.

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
the player, the floor and the objects, and waits only for what is left before it draws. While it draws, the blitter has the memory first (`BLTPRI`), as the CPU mostly waits for it then.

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
The far rows of a road are stored half as wide, two side by side, as there is little road in them. Only for the farthest eight does `floor.s` have to make sure that it does not look at the one beside (`FAR_SAFE`).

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
objects beyond it are cut off at its edge. A negative one bends the ground up towards the sky.

For each of more than ninety hills the PC has worked out how many lines show each row: mostly one, but none of some and two or more of others (`floor_counts`). So
`floor_update` goes through the rows once, far to near, and writes each straight to its lines in the copper list. Near rows go four at a time, and mostly all four are in one band and on one line
each, which has a loop of its own at about 170 cycles a line. The game changes `hill` gradually, as it does `bend`.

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

With the backdrop, at most 32% of the CPU's time in a frame for the road, 29% with the racer's horizon, and 26% for the checkerboard. That is without the display, which competes for chip memory: on an A500 with nothing
else it takes nearly twice as long. The road is the largest single cost.

### A second road (`games/racer/fork.s`)

Where the road divides, the other one is drawn on the front playfield, before the objects, by the CPU: on flat ground it is a triangle, so each line only needs to know where its middle is. The copper gives one of the front's
colours the first road's tarmac on every line, so that they look like one piece. There are two kinds. In a split the road opens down the middle and both halves bend away; then the
rows of the back playfield beyond the fork have a bend and a shift of their own. `floor_update` does its rows in three parts for that: as far as there are lane lines beyond the fork, the rest beyond it, and those before it (`.divided` in `floor.s`).
The CPU draws the second road line by line with everything in registers: first the two kerbs, each with one or two long words from a table of masks, then the wide part. At a branch the road goes straight on:

![Branch](../docs/branch.png)

## The backdrop (`backdrop.s`)

Mountains and clouds, in the floor's two planes, which have nothing else to show above the horizon. A strip 48 lines high and 512
pixels round, after which it repeats. It has three colours, but they can be different on every line, so the clouds at the top and
the mountains at the bottom each have their own three, and the mountains fade into the haze at their foot.

There are no blits, and while the horizon stays where it is the CPU only has the sideways position to change: 48 words. When the
horizon moves, so do the strip and its colours. Over the brow of a hill the backdrop sinks with the road; a climb hides it.

In the racer it turns with the road: `track.s` adds up the bend over the distance, so the mountains are in the same place each
time a point on the track is reached. In the shooter it moves a quarter as far as the ground does.

The pictures are drawn by `engine/tools/make_backdrop.py`: `alps`, `crags` and one for each of the racer's other places. A game's `game.cfg` names the one it uses.

## Hardware sprites: the player and the text

Six of the eight sprites are free. The other two are lost because scrolling the floor needs one more word fetched at the left of
each line, in their place. The six are used at least twice on the way down the screen.

**The HUD** (`hud.s`) has the top 33 lines: 12 characters across, in three rows, half at each side. Only characters that change
are drawn.

**The player** (`player.s`) has the rest: the sprites are joined in three attached pairs, 48 pixels wide in 15 colours. The copper
makes the change on line 34 (39 in the racer, whose own panel is taller), giving each sprite a pointer, a position and a control word, and all of them other colours: 39 moves,
in the gap above the backdrop. Showing another frame is only a change of pointers, so nothing is copied or blitted, and nothing
has to be cleared or sorted. Another palette costs nothing either: the racer's brake light, the tread that moves as its wheel
turns, and the flicker of the pilot's jets are all palettes. The parts that change have palette numbers of their own (`tag`
in `render.py`).

The empty lines above a figure are not stored: `player_shape` says how many lines each frame has. The racer has 25 frames: 9 from one lean to the other, and 16 for crashes. The shooter has 75: 7 of banking and 8 of running, from each of five
viewpoints. The pilot always heads for the vanishing point, so he is seen from his right at the left of the screen and
from his left at the right. That takes 117,000 bytes, and no time.

The smoke from the back tyre in a sharp bend (`games/racer/smoke.s`) is two overlays, which take turns.

### The racer's panels (`games/racer/panel.s`)

A game can have a panel of its own in place of `hud.s` (`OWN_HUD`). The racer uses each of the six sprites six times on the way down, so there is always an empty line between two uses:

| Lines | |
|---|---|
| 2-9 | The words SCORE and SPLIT, three sprites each, in the letters of the high scores. Before a fork LEFT and RIGHT, on the title SCORE and BEST |
| 11-18 | The numbers in the same way, or the names of the two places |
| 20-37 | The time left, a sprite for each digit, and the FPS in small letters at the left |
| 42-231 | The bike, with rain or snow above it, or before a race the logo or the high scores |
| 234-255 | The power band and a row of small words, and under those the speed and the stage |

It cannot be any taller at the top: the copper hands the sprites over on lines 39 and 40, and on line 41 the list for the road begins. The bike stands 14 lines higher than the screen would allow, to leave room.

Everything there has four colours, and the copper changes them from line to line. At the top there is room for that in the list. Further down the list is the road's, with a fixed number of moves on
each line. But the road's colour 9 is the same on all near lines, so from `PANEL_LINE` (232) on, the move that sets it is free, and it is the last on its line. On the first such line it is a jump to
a piece of list elsewhere that hands the sprites over and jumps back; on the second a jump to another that sets their colours; and on the other 22 it sets one colour. The two jumps need both of
the copper's pointers, and the end of the list puts them back for the next frame. On the title the logo's colours are in the move that the road's divisions use, as there are none.

The title's sprites are in memory that otherwise holds the mask of the crashed bike. Only letters and digits that differ are drawn, and one part of the panel at each update.

### High scores (`games/racer/scores.s`, `engine/src/disk_write.s`)

The table takes turns with the logo, in the same sprites and the same memory. While one is changed for the other the sprites are off, on every copper list.

Scores are the first sector of track 29. A whole track is made and written at once, in the ordinary format: a sector each frame into the disk buffer (at most a third of a frame), then one turn of the disk
without the CPU. It is read back and compared, and tried again if it is wrong. A long gap comes first, so the end can go over it whatever speed the drive has. Tracks below 80 need no precompensation.

Before that, the game reads track 28, the other side of the same cylinder. It is never written, and says whose disk this is: if a player has put another in, nothing happens to it.
All this waits until the disk has nothing else to do, and loading a stage waits for it, for a second or so. A track that cannot be read is given up after six tries, unlike a stage's.

### Weather in the sprites (`games/racer/weather.s`)

Between the panel and the top of the bike the player's six sprites have nothing to do, and a sprite can be used again further down. So each has a chain of nine small pictures and then the bike: rain, snow or blown sand,
in 27 places at a time. The chains are at the end of the memory for a stage's set. The bike's picture has to be copied under them when it leans another way: the blitter does that as soon as it has cleared the screen (`bike_copy`), in a third of the time.

### Wide sprites on AGA (`games/racer/wide.s`)

The AGA chips can fetch 64 pixels for each sprite. The bike then needs one attached pair, made at the start from the same six narrow sprites, and three more are used for what falls (`fetch.s` leaves no more than five). Each has a chain of eleven or twelve pictures from
the top panel down to the lower one, so the weather covers the whole screen, in front of the road and behind the bike. Two of them are near, and one has smaller things that fall more slowly. Only the places are worked out for
each update: about 35 pairs of control words.

![Rain in London and blossom in Japan](../docs/wide_weather.png)

`FMODE` is for all sprites at once, and the panels are narrow. So the copper sets it with two moves: to wide where the player gets the sprites, and to narrow at the start of the lower panel. `BPLCON4` goes with it: the even
sprites take their three colours from 32 on, where they have their own, and the odd ones share the bike's. The older chips take no notice of either register. The pictures and chains need 90K of chip memory above the first 512K; without it the
game uses the narrow ones.

### The picture fetched faster on AGA (`engine/src/fetch.s`)

The five planes take 105 of the 227 times on the bus in each line, and the blitter waits. The AGA chips can fetch 32 pixels at a time, which takes half of that: 60 more in each line, or 30,000 cycles in each frame. It has to start 32 pixels
before the picture then, and that is where the last three sprites get their data. The panels need six sprites. So the copper changes from one way to the other below the top panel, and back at the lower one.

All addresses have to be multiples of 4. A row of the screen buffers has two more bytes for that (`ROW_LEFT`), on every machine. `floor.s` runs unchanged: at the start the table of columns gets steps of 32 pixels in place of 16, and the length of a
line is changed in the twelve instructions that have it in them (`FETCH_HERE`). `fork_check.py` follows whole copper lists, and checks that every line shows the same pixels both ways.

### Crashes, smoke and rivals

In a crash (`games/racer/crash.s`) the rider parts from the bike. He has the sprites to himself, and the bike is an overlay, as are the
dust and his shadow: images at one size only, drawn with the blitter over the scene (`overlays` in `engine.s`). Overlays have the
scenery's seven colours, one of which is a red for the bike. The wreck's frames are stored without masks, to save memory: the one that is shown gets its mask made when it changes.

The racer's rivals (`games/racer/rivals.s`) are ordinary objects, drawn with the blitter. They come level with the player, much nearer
than the scenery is ever looked at, so they have five sizes beyond the usual largest (`le_closer`). An object with no image is left
out, which is how a rival behind the player or too far ahead is hidden.

The other way to use them would be side by side: 96 pixels wide, but 3 colours, which the copper could change on each line. That
would suit something wide, such as a car. For a figure 48 is enough, and 15 colours anywhere are better than 3 a line.

While there is no player, and the game has no panel of its own, the copper gives the sprites the HUD's middle panel instead: five rows for titles, messages and tables.

`make_sprites.py` turns `player.png` (frames 48 wide, side by side, 16 colours) into sprite data. The pictures come from each game's
`make_player.py`, which builds the figure from 3D shapes that flow into one another, and renders it in each pose with light, shadow and shine
(`engine/tools/render.py`). All the frames then share the 15 colours that suit them best.

## Starting up, and memory

The disks have no file system. The boot block (`boot.s`, from the IK+ project) finds the drive it was started from and the memory
fitted, takes the machine from Kickstart, and loads the game with the
[4489_byteloader](https://github.com/MarkyTurtle/4489_byteloader): any number of bytes, from anywhere on the disk, to any
address. After that nothing of the system is left, and the game has all of memory from `$400` up.

What is loaded at the start is packed (LZ4, by `engine/tools/pack.py`), with `unpack_boot.s` in front of it. That tries out how much chip memory there really is and whether other memory can be written to, unpacks
the game, and places it. `link.py` has split it in three: what only the CPU uses (code, tables, variables), what the custom chips read, and what is empty at first. Where there is other memory the
first part goes there, which leaves its place in chip memory free (`spare_chip`). `startup.s` also keeps which processor Kickstart found (`processor`), looks for the AGA chips (`aga`), and measures how fast the machine is (`machine_time`), for accelerators that Kickstart does not know.

| | Memory in use | Free in 512K |
|---|---|---|
| Racer | 486K | 20.4K |
| Shooter | 432K | 75K |

(K = 1,000 bytes. The loader needs the top 16K, `$7C000`-`$7FFFF`, only while loading.) With 512K of other memory the racer has 80K more of chip memory. It uses 31K of that for scenery, or 68K on a fast machine.

### The picture while it loads (`loading.s`)

The boot block loads files one after another, and one of them can be called before the next is loaded. The first is a picture of 320 x 256 in 32 colours, 21K packed. It goes into the memory between where the game will be unpacked to and what it is unpacked
from, so it can stay until the game is complete, and takes nothing from it. Five of the colours change from line to line, by the copper. An interrupt turns nine more round, which makes the road rush past and the sparks fly, and lights the bar: by the
cylinder that the head is on, and then by time, while the game is unpacked. The 4489_byteloader does not mind the interrupt. All of it makes the start about two and a half seconds longer.

![Loading](../docs/loading.png)

## Sound (`music.s`)

The vertical blank's interrupt plays the music, so it keeps time when the game drops a frame. A sound channel must be off for a moment before
it can start a new sample. The interrupt turns it off, and the copper turns it on again 28 lines down, in the list that starts every frame, so
nobody waits. The game's own sounds (`games/racer/sound.s`) are short waves that loop for ever, of which only pitch and volume change.
They need no such care, and little memory: the engine is 128 bytes. A module without a sound in it is noticed, and costs nothing.

## Loading during the game (`disk.s`, `zx0.s`)

A set holds more than it seems to. Something beside the road goes through its largest sizes in a few frames, so there two or three steps share
one image, which halves the memory. That makes room for two lots of scenery in each stage, which change over half way without
loading anything, and for second pictures of what moves: windmill sails, casino lamps, cheering people. The first set also has the start banner and
lights, and the last the finish banner, podium, cup and fireworks (`games/racer/ceremony.s`), and frames for the player's sprites.

What is loaded during the game is packed with ZX0 (`salvador`, called by `engine/tools/pack.py`). It takes 21 cycles a byte to unpack where LZ4 took 16, and makes the stages a fifth smaller. `zx0.s` keeps to the same calls as `unpack.s`: it stops after any number of bytes, between two or in the middle of a copy, and goes on in the next picture. The program itself stays with LZ4, as that is unpacked while somebody waits.

The racer has twenty-five places, each with up to 68K of colours, horizon and scenery, and memory for one. A race goes to seven of them, or eight. They are packed to between 14K and 28K, and lie on the disk one straight after another: a load brings in whole tracks, and what else is on the last of them must fit in what there is to spare for unpacking (`on_disk` in `make_stages.py`). The next is loaded over the last around the
checkpoint, while nothing stands beside the road (`games/racer/stages.s`). The disk hardware reads whole tracks into the boot block's old buffer
without the CPU, and three sectors are decoded in each frame, at most a third of its time. There is that much to spare, as there is no scenery to
draw. A set is loaded into the end of the memory that it is unpacked to, a kilobyte at a time. The bike never waits: until everything has arrived there is just nothing beside the road.

The colours and the horizon come first. The changeover is in four steps that were worked out by `make_stages.py`: the backdrop's colours go
to those of the sky behind it, the picture is changed while it cannot be seen, and the new one appears. All images use seven colours
in the same roles (`make_scenery.py`), so the rivals and the wreck suit every stage's palette.

### Masks

The sets have the images' masks only as empty room, as a mask is nothing but what any of the three planes has. `make_masks` in `stages.s` fills them in after unpacking, some each time, in about ten updates for a set on an A500. That takes a sixth
off what is on the disk, 115K, and each set is loaded that much sooner.

### More shades than colours

Seven colours are few, and flat areas with a black line around them look like a cartoon. So the pictures are rendered with light, shade and the shadow of things on themselves, kept that way, and only given the seven colours when each size is made
(`engine/tools/tones.py`). Between two colours that are not far apart there is a third, a checkerboard of both. There are no outlines, only edges that are darker away from the sun. Small sizes have no checkerboards: far away they would flicker.
The rivals are in memory all the time and are shown in every stage's colours, where 5 and 6 may be two greens, or blue and yellow. So those are never mixed with each other (`shared` in `tones.py`).

Where it rains or snows (`MIST` in `make_stages.py`) there is mist. The road, the hills and the lower sky go over to the haze earlier, and as a size stands for a distance, the smaller a picture is the more of the haze's colour is mixed in before it gets
its seven colours. All of that happens on the PC, so it costs the game nothing.

### 25 pictures a second (`games/racer/rich.s`)

The vertical blank shows a new picture only if the last has been there for `frame_least` fiftieths. To the game a picture that is held is like one that was late: it goes on by two fiftieths in the next update, so the race is the same. The extra scenery is
at the end of the list of objects, and `objects_used` says whether the loops go that far, so it costs nothing at 50. When the option changes, `find_spare_memory` decides again what fits, and if that is something else the stage is loaded again.

### The route map

The places are a tree (`TREE` in `make_stages.py`), and `make_map.py` makes a picture of it from the horizon, colours and scenery of each: 320 x 256 in 5 planes, with 22 colours of its own for each row of the tree. After a
race it is loaded as the next set would be, in the background, while the title's camera goes along an empty road, and then shown in place of the game's screens with a copper list of its own (`map.s`). It needs no memory of its own. The bike is two sprites, one over the other.

### More on bigger machines

After the set, a machine with memory for it loads another part of 30K (`tiers_wanted` in `stages.s`), with two more kinds of things for beside the road, and if it is fast one of 57K, with the blocks for gateways, and a landmark. Each comes with patterns of its own, that say what stands where.
Gateways and landmarks are too many images for a slow machine, so that does not load them. On those machines some places also have a few objects less at a time (`thin`).

Three screens are used in turn, so one slow update does no harm if the one before it is still waiting to be shown. Work that can wait asks `spare_time` (`display.s`) first: unpacking the next stage, making its masks, and changing the colours by a
step. If nothing is waiting, it is put off, up to twelve times altogether, and done twice at a time later.

How slow is slow? To measure it, count the updates that `elapsed` says took more than one fiftieth, over a whole race, on a machine with nothing but chip memory. FS-UAE always has other memory, so in `unpack_boot.s` what the boot block says about it has to be cleared for that.

### Colours that change on the way

A set can have a second set of colours, for everything on the screen, and the game can go over to it at once or slowly (`look_wanted`, `look_time`). Together with `view_far`, beyond which no objects are drawn, that makes:

* a sandstorm (`storm.s`), which also has a side wind and drifts on the road;
* fog (`fog.s`), and lightning, for which a pale version of the colours is worked out just before it strikes. The front playfield keeps its own, so things stand dark against the light. It flashes twice for each
  strike, with seconds in between, for the sake of those who are sensitive to it;
* tunnels (`tunnel.s`). Outside, the front playfield is a rock face with a black mouth in it, which grows until it fills the screen. At that moment the colours change, and the sky is the roof. Inside, ribs and lamps come past. It is
  all rectangles, filled by the blitter one plane at a time. Through the far end the road beyond can be seen: from the horizon down to where the end stands, the copper list gets the outside's colours, as on a bridge, and two rectangles
  are the walls beside the opening. The ground is colour 0, and so is the
  border of the screen. To keep the border as dark as the tunnel, the copper changes colour 0 twice on those lines, at the right edge of the picture and at the left. That is a wait and a move more than there is room for, so the moves have
  another order there, and colour 9 stays the same (`tunnel_daylight`). The road in the tunnel is seen through its mouth in the same way, the other way round, as soon as the rock covers the rest of those lines (`mouth_open`). It gets clearer as the bike comes nearer.

### Bridges

On a bridge (`bridge.s`) the ground beside the road is water. That is not a second set of colours: from the row of the road where the bridge begins to the one where it ends, the copper list gets other ground colours after `floor_update`, so
the shore comes nearer as everything else does. The road is flat there, so row n is n lines below the horizon.

Towers are rectangles, as in tunnels. Cables and railings are blitter lines from point to point, 512 apart, where the posts are. They are in one plane, so only that one is cleared. Just in front of a tower they
also take away the other planes' bits, or they would change colour there. It all takes less than 2K of code and tables and no images, and a bridge can go wherever the road is flat for long enough. A slow machine draws
half as many pieces, and nothing far away but the towers.

All of it, the gateways, the signs, the hazards and the roadworks depend on the distance alone, and keep nothing in memory from one update to the next.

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

## Structures (`compose.s`)

Something large can be a list of parts, each an image and a place. It has a `LADDER_ENTRY` for each size like an image, so an object can be either, and it is sorted as one.

Images come in steps, so if the places did too, the whole thing would jump from size to size. They are worked out for the exact distance instead, two multiplications for each part. Each part's image is the next size up from what it should be, never a smaller one, and is drawn around its middle. So neighbours always overlap, now more, now less. When a part changes its size, its edge moves a pixel or two over or under the next part, and the whole grows as smoothly as the road. The blocks also come in more sizes than other images, as many as there is memory for.

The racer's gateways are made that way (`games/racer/blocks.py`). Each place has a kit of two to four blocks, such as a piece of tower and a piece of wall. A kit takes 6K to 21K.

A gateway has to open up as it comes over the player, but images do not grow any more when they are nearer than `Z_NEAR`. For the last few updates its legs move apart, and what is across the road rises over the screen, as closely packed as before: a block that leaves at one side comes in at the other. Gateways are half as high as they were at first, only just higher than the camera, and stand in rows of three, or of ten and more in some stages (`over_at`). While a long row goes by there is only a third of the scenery, and no landmarks. Close by, a gateway covers more of the screen than anything else, so its blocks have no mask if they have no holes: `draw_solid` moves three words for each word of the picture, not four, and what cannot be seen is left out (`blocks.py`).

![Gateways](../docs/gateways.png)

The landmarks are single pictures again, as they are turned to the road and nothing in them is the same twice. Each is cut into up to five pieces, one of them a rectangle without holes, which needs no mask. Those pieces have to fit, so
they all grow in steps, and `le_height` of the whole has the scale for its size. The planes of what is loaded are stored column by column, which packs a quarter smaller; `make_masks` puts them in order.

A gateway has depth: three rectangles from the edges of its front to where those of its back would be, 44 further away (`draw_depth`), in the two colours there is most of on its legs in the shade, one of them for the courses. A second
set of darker blocks looked the same and took five times as long.

## Rotation

About the line of sight only. Positions are rotated exactly. Images come at 16 angles, but all sizes at all angles would be
sixteen times the memory, so they are made when needed and kept in the run-time cache. Round things can stay upright.

## Making sizes at run time

One axis at a time: rows first (copy bands, dropping a line between them), then columns (copy strips, dropping a column
between them). 64 to 52 pixels is about 26 blits that way, against 169 for tiles between every dropped line and column. A
small budget per frame, and the nearest ready size until the right one is done.
