# How it works

A tour of the racer, one part after another: what it does, how, and where to find it. The reasons, the sums and the costs are in [engine/DESIGN.md](engine/DESIGN.md). Everything is 68000 assembler that owns the
whole machine; the tools that prepare the data are Python and run on a PC.

* [One frame](#one-frame)
* The picture: [the road](#the-road), [hills and bends](#hills-and-bends), [forks](#forks), [the horizon](#the-horizon), [scaling](#scaling), [drawing](#drawing), [the bike](#the-bike-and-the-panels), [weather](#weather)
* Things along the way: [scenery](#scenery), [gateways and landmarks](#gateways-and-landmarks), [tunnels](#tunnels), [bridges](#bridges), [hazards](#hazards), [rivals](#rivals), [crashes](#crashes)
* The machine: [loading from the disk](#loading-while-riding), [memory](#memory), [50HZ and 25HZ](#50hz-and-25hz), [which Amiga](#which-amiga), [sound](#sound), [scores and options](#scores-and-options), [starting up](#starting-up)
* [Testing](#testing)

## One frame

The main loop is `run_game` in `engine/src/engine.s`. CPU and blitter work side by side: while the blitter clears the old picture, the CPU works out the new one.

| Blitter | CPU |
|---|---|
| | Take the next of three screens. Read the joystick, move the bike, the rivals and the race (`game_update`) |
| Clears only the rectangles that were drawn on that screen last time. Its interrupt starts each next one | The bike's sprites, the road's copper list, the panel; where each object is and how large; sorting by distance |
| Copies the bike under the weather, draws the second road at a fork | Waits for the clearing |
| Draws all objects, far to near, one blit each | Sets up the next blit |
| | Hands the screen over. The vertical blank shows it |

With three screens a frame that takes a little too long is made up for by a quick one before it. Speeds are in fiftieths of a second, not in frames, so the race runs at the same speed when a frame is late.

The hardware's jobs:

| | |
|---|---|
| Copper | The road, sky, horizon, water, tunnel light, and the panels' colours |
| Blitter | Everything that stands beside or on the road, tunnels, bridges, tyre smoke |
| Sprites | The player's bike, the panels, rain and snow |
| Planes 1-3 (front playfield) | What the blitter draws: 7 colours |
| Planes 4-5 (back playfield) | The road and the horizon |

## The road

`engine/src/floor.s`, `copper.s`, `engine/tools/make_floor.py`

**The road is never drawn.** Its picture is made once, on the PC: 1,024 pixels wide, with a row for each distance, already in perspective. While you ride, the copper chooses on each line of the screen which row of
that picture is shown and which part of it, with the modulo and the scroll register. So the road costs no blitter time, and nothing has to be cleared.

* **Forward:** there are two versions of each row, light band and dark band. Swapping them in turn makes the stripes come nearer.
* **Colours:** the kerb, the tarmac, the lines and the grass get new colours on each line, and fade into the haze far away.
* **Cheap where nothing changes:** near rows are worked out four at a time, and colours are only written where they are different from before.

## Hills and bends

`engine/src/floor.s`, `games/racer/track.s`

A bend moves each row sideways by `bend * z / 65536` pixels. A hill moves the ground up or down the screen by `hill / u`, where u is the line. How many lines each row then gets is in tables for more than ninety hills, made on the PC. Over a brow
the road ends early, and what is behind it is cut off at the edge.

The track is a list of sections: length, bend, hill. Everything depends on the distance alone, so the road is the same in every race and at every frame rate. Objects use the same sums, and so stay where they belong on it.

## The sea beside the road

`games/racer/coast.s`

The road is a picture in four colours, and the sea needs none of its own. The kerbs are blue and white, the same all along the road and on both sides of it, so whatever is painted beside the road in those two colours stays as it is: blue is water, white is foam and the light on the waves.
The game paints it into the road's picture, left of the kerb, a row for each distance and band. After that it costs nothing: the copper moves the water with the road, round bends and over hills, and the bands make it rush past.

The sea can come and go. Each coastal stage has a list of where it begins and ends (`COAST` in `coast.s`). Where it begins, rows are painted from the horizon on, each when the shore has come as near as that row is, and where it ends they are cleared in the same way. So the shore comes nearer as everything does, and no more than six rows change in each update.

Boats and windsurfers are only put on the horizon where there is sea at that distance. They sail the same way as the bike, the slower the further out they are, and weave a little. They stop where their piece of sea ends.

## Forks

`games/racer/fork.s`

Two roads at once, on hardware that shows one:

* **A split:** the road opens down the middle. From the fork on, the copper's road bends one way, and the CPU draws the other in the front playfield, line by line: two kerbs from a table of masks, and tarmac between them. The copper gives a colour of the front playfield the
  tarmac's on every line, so that no one sees where one ends and the other begins.
* **A side road:** the main road goes straight on. If you ride over the kerb into the other, the two change places at the moment when both look the same: the road taken becomes the copper's, and the one left behind is drawn. Then the view turns.

The choice says which stage is loaded next. The tree of stages is `TREE` in `make_stages.py`.

## The horizon

`engine/src/backdrop.s`, `engine/tools/make_backdrop.py`

Mountains, cities and clouds use the road's own two planes, above the road. It is a strip that goes round, moved by the copper: no blits. It has three colours, but other ones on each line. In a bend it turns with the road, and behind a hill it sinks.

## Scaling

`engine/tools/make_ladder.py`, `engine/src/objects.s`

Scaling a picture with the blitter takes about six times as long as drawing it. So nothing is scaled in the game. The PC makes up to 25 sizes of each picture, 9% apart, and a table turns distance into size. An object costs two multiplications to place, and two more to follow the road.
Sizes that go past in a few frames share a picture, which halves the memory.

On its own that would make large things grow in jumps of up to 30%. There are two answers:

* **Tiles** (`draw_tiled` in `engine/src/draw.s`): the picture is cut into three columns and two or four rows, and each tile is put where it belongs at the exact distance. The outline is always right, and what is lost at the joints is a few pixels. It takes the CPU seven times as long as one picture, so a slow machine only does it while it is ahead of the display (`tiles_update`).
* **Sizes in between** (`games/racer/finer.s`): with chip memory to spare, the game makes a picture for each size that has none, from the next larger one, by leaving out lines and columns. A few lines in each frame, only when a finished picture is waiting. After some seconds a stage has up to 170 more of them. An A1200 also draws those in tiles, so everything has exactly the right size. Its landmarks get a piece for every size too.

The pictures are rendered with light and shade and get their seven colours only when each size is made (`tones.py`), with a checkerboard between two that are close. All stages use the seven in the same roles, so one rival suits every palette.

## Drawing

`engine/src/draw.s`, `engine/src/compose.s`

Picture, mask and screen are interleaved, so one blit draws all three planes, whatever the height. Objects are sorted by distance and drawn far to near. Large pieces without holes need no mask, and take three quarters of the time.

The screen is never cleared as a whole. Each of the three screens has a list of the rectangles drawn on it, and only those are cleared, by a chain of blitter interrupts.

## The bike and the panels

`engine/src/player.s`, `games/racer/panel.s`, `make_player.py`

The bike is six hardware sprites in three pairs, 48 pixels wide with 15 colours of its own. Another lean is another set of pointers: nothing is drawn or cleared. The brake light and the turning tread are palettes.

The same six sprites are used six times on the way down the screen: words, numbers, the timer, the bike, and two rows of the lower panel. The copper hands them over between the lines, and changes their colours on each line, which is where the metal look of the digits comes from.

## Weather

`games/racer/weather.s`, `wide.s`, `storm.s`, `fog.s`

* Rain, snow, blossom, ash and sand are the bike's own sprites once more, in the empty space above it. On AGA machines they are 64 pixels wide and cover the whole screen.
* Fog, the sandstorm, tunnels and lightning are a second set of colours for the whole screen, and how far one can see. The change can be slow or at once.
* Where it rains or snows the small sizes, which are far away, are paler. The PC does that, so it costs nothing.
* Rain takes some grip away, and the wheels throw up spray (`smoke.s`). The sandstorm has a side wind.

## Scenery

`games/racer/stages.s`, `make_stages.py`

A pattern says what stands beside the road at what distance. As the bike moves on, things that have gone by come back at the horizon as the next ones in the pattern. Halfway through a stage a second pattern takes over, with other things.

## Gateways and landmarks

`games/racer/over.s`, `blocks.py`, `engine/src/compose.s`

A gateway across the road would be too large for one picture. So it is built from two to four kinds of blocks, used many times, each placed for the exact distance so that the whole grows smoothly. Three filled strips make its inner sides. Landmarks are single pictures, cut into pieces.

Gateways come into view at the horizon. If their pictures arrive from the disk later than that, the ones that should have been seen already are left out (`over_from`).

## Tunnels

`games/racer/tunnel.s`

Outside, a rock face with a black mouth grows until it fills the screen: rectangles, filled by the blitter. At that moment the colours change. Inside, ribs and lamps go by. The road can be seen through the mouth, and daylight at the end, because the copper gives the lines beyond the
opening the other place's colours.

## Bridges

`games/racer/bridge.s`

The water is the grass in another colour, from the row of the road where the bridge begins to where it ends. Towers are filled rectangles, cables and railings are blitter lines. There are no pictures, so a bridge takes less than 2K and can stand in any flat place.

The waves are done as [the sea beside the road](#the-sea-beside-the-road) is: short white dashes painted into the road's picture on both sides of it, a few rows at a time, from where the water begins to where it ends. The copper moves them with the road, so once they are there they cost nothing.

## Hazards

`games/racer/hazards.s`, `storm.s`, `works.s`

![Hazards](docs/hazards.png)

| | Where | What it does |
|---|---|---|
| Ice | Snow, the Alps, Norway | No grip for most of a second: the bike slides on to its side |
| Oil | City | The same |
| Wet leaves | Autumn | A shorter slide |
| Puddles | Jungle, London, the night | Spray, a little slower, a small push |
| Fallen rocks | Petra, lava | A crash |
| Sand | Desert, in the storm | Slower |
| Roadworks | Rome | A lane closed by cones and barriers |

They are a list of distances and places on the road (`hazard_at`), always with room to pass, and never in a sharp bend, a tunnel or on a bridge. Each stage's picture comes with its set. The rivals know about the rocks and the roadworks, and move over in time.

## Rivals

`games/racer/rivals.s`

Up to eight. Each has a place on the road, a speed and a line that it likes, and moves over for bends, for the others, for a slow player and for what is in the way. With enough memory they are seen from the side they are on. Bumping into one pushes both apart; running into one from behind is a crash.

## Crashes

`games/racer/crash.s`

By speed: a knock, a slide, or over the top. The rider keeps the hardware sprites, and the bike becomes a picture for the blitter that tumbles after him, with dust and a shadow.

## Loading while riding

`engine/src/disk.s`, `unpack.s`, `games/racer/stages.s`

There are twenty-five places, and memory for one. **The next is loaded while you ride**, over the last:

1. After the fork the scenery thins out, and at the checkpoint there is none. That is the moment at which the old set can go.
2. The disk hardware reads whole tracks by itself. The CPU decodes three sectors in each frame, never more than about a third of its time.
3. The set is packed (ZX0, which makes the stages a fifth smaller than LZ4 did), and is unpacked over itself, a kilobyte at a time: it is loaded into the end of the memory that it is unpacked to, so it needs no second buffer.
4. Colours and horizon come first. The old horizon fades into the sky, is changed while it cannot be seen, and the new one appears.
5. The masks are not on the disk: the blitter's masks are made from the pictures, a few in each frame.
6. The scenery grows from the horizon. On larger machines two more parts follow: more things, then gateways and a landmark.

A bad read is tried again. The bike never waits: until all is there, the roadside is empty. The disk routines use no part of the operating system.

## Memory

`engine/tools/link.py`, `engine/src/unpack_boot.s`

The whole race fits in 512K, screens and disk buffer included. The program is in three parts: what only the CPU uses, what the custom chips read, and what is empty at first. If there is other memory, the first part goes there, and the room it leaves in chip memory is used for more scenery. The build stops if a stage has too much, and first tries everything a little smaller.

## 50HZ and 25HZ

`games/racer/rich.s`

An option on the title:

| | |
|---|---|
| 50HZ FAST | As many pictures as the machine can do, up to 50 a second |
| 25HZ RICH | Each picture stays for two fiftieths, and the time goes into up to two and a half times as much scenery, closer rows of gateways on a fast machine, and gateways and landmarks on an A500 with other memory |

The race is exactly the same in both, as everything goes by time and distance. The change takes effect at once; if other pictures are needed, the stage is loaded again.

Rich must never be later than two fiftieths, or it is seen at once. Two things keep it there:

* A new stage is unpacked, and its masks are made, mostly in `idle_work`: while two finished pictures wait to be shown, and the CPU would only wait as well. Each update does no more than a small share itself.
* Some of the extra scenery stays out (`EXTRAS_OUT` in `stages.s`): more of it on an A500, and most where the gateways or landmarks are large (`EXTRAS_FEW`).

## Which Amiga

The game looks at the machine when it starts: how much chip and other memory, which processor, how fast it is (measured), and whether it has the AGA chips.

| | |
|---|---|
| 512K | The whole race. In a few places a little less scenery at a time |
| 512K and 512K other | More kinds of scenery, more sizes of it, rivals seen from the side |
| Fast processor | Gateways, landmarks and spray in the rain as well. With 25HZ RICH an A500 has spray too |
| AGA | The picture is fetched 32 pixels at a time, which leaves the blitter about 30,000 more cycles in each frame. Sprites 64 pixels wide |

## Sound

`games/racer/sound.s`, `engine/src/music.s`, `make_sounds.py`, `make_music.py`

Two channels for the game and two for the music. The engine, the tyres and the crashes are short waves that repeat, a few hundred bytes in all: speed changes the pitch. Effects have ranks, so a crash is heard over a bump. In a tunnel the second channel plays the engine again, a moment later and quieter.

The music is a ProTracker module on the other two channels, played from the vertical blank, so it keeps time when a frame is late.

## Scores and options

`games/racer/scores.s`, `controls.s`, `engine/src/disk_write.s`

The five best scores and the options are in one sector of the disk, in the normal Amiga format. The track is written, read back and compared. Before that the game checks that it is still its own disk. The write takes a third of a frame at most, so the title goes on moving.

## Starting up

`engine/src/boot.s`, `loading.s`, `startup.s`

The disk has no file system. The boot block takes over the machine and loads a picture first, in 32 colours, with a road that moves and a bar that shows how far the disk is. Then come the program, packed, and the first stage.

## Testing

`games/racer/play_race.py`, `engine/tests/`

Each build plays five whole races by itself, in an emulated machine that checks the hardware's rules: no blit outside a screen or on the one that is being shown, no late sprite, every stage loaded, every mask right. It looks at what is seen, too: the timer, the map, gateways that come from the horizon, hazards that do what they should. Other tests check drawing and
road pixel by pixel, disks with bad sectors, and the start on five different machines.
