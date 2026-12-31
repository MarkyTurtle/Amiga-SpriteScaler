# Building

You need Python 3, a C compiler, vasm (68000, Motorola syntax) and salvador, which packs with ZX0:

```
git clone https://github.com/MarkyTurtle/vasm-mirror.git vasm
cd vasm
make CPU=m68k SYNTAX=mot
sudo cp vasmm68k_mot /usr/local/bin/
cd ..
git clone https://github.com/emmanuel-marty/salvador.git
make -C salvador CC=cc
sudo cp salvador/salvador /usr/local/bin/
```

Then, in this repo:

```
pip install -r requirements.txt
./build.sh
```

That tests the engine and makes `build/racer/Racer.adf` and `build/shooter/Shooter.adf`. `./build.sh racer` builds one game.
`KEEP=1 ./build.sh` also copies the disks to `disk/`, the copies in the repo: do that when a version is worth keeping, not for
every build. GitHub builds the disks on every push, as a download.

| Check | Meaning |
|---|---|
| drawing | `draw_image` and `start_clear` run on an emulated 68000 with a model of the blitter. 1,080 images, many hanging off the edges, compared pixel by pixel; nothing written outside the screen |
| floor | `floor_update` runs on an emulated 68000, then the copper list is followed line by line as the display would. 783 views of the road, checkerboard and backdrop at different heights, hills and bends, every pixel and colour compared |
| track | The racer's track has the same bends and hills however it is driven: 12 drives from start to finish by different ways, in steps of random sizes and with stops |
| crash | The racer's crashes: into each kind of scenery at every speed, from both sides. The right kind of crash, the same at any frame rate, and always back on the road at the end |
| fork | Both roads of a fork, one drawn and one made by the copper, are followed line by line at 310 places before and after it, and compared with the shape they should have. And 800 of the rectangles that tunnels and bridges are made of (`fork_check.py`, run on the finished program) |
| rivals | The other bikes: always on the road and at a distance that can be drawn, round a slow player, the right result from every kind of touch, and the same race every time |
| music | `music.s` plays the game's module and twelve made of random notes with every effect it knows, on an emulated 68000, next to another player written in Python. Period, volume and sample must be the same in every tick |
| disk | Writing a track and reading it back, and a protected disk left alone. Loading while a game runs: 72 loads from four drives, some with bad reads or a late drive. Everything arrives, and nothing else is touched |
| unpack | `unpack.s` on blocks of all kinds, in parts of all sizes, over themselves |
| boot | Each disk is booted on five emulated machines with a model of the floppy drive: with chip memory only, with other memory, with more chip memory, and so on. The game arrives complete where it should, its empty memory is clear, and it is told the right drive and memory |
| race | Two whole races are ridden from the racer's disk by each of five ways through the tree, which between them go everywhere, on three machines (plain, with other memory, and fast), on an emulated 68000 with models of the blitter, the vertical blank, the drive and the joystick. Every blit stays inside a screen that is not being shown, the blitter is never disturbed while it works, and nothing goes wrong on the way. The second race goes on to the finish and the cup, with the fanfare. On the way the rider takes the roads he was told to, and is put on the grass at a tunnel, and on the fast machine at a gateway, where he has to crash. He rides with the joystick, its two buttons or the mouse, and goes through the options. The score, the high scores on the disk and the route map are looked at too. Weather, tunnels, gateways and the extra scenery must be where they belong, and nowhere else |

## Adding an image

1. Save it as an indexed PNG with the same 8-colour palette as the game's others, up to 304 x 255: in `assets/`, or in the game's own
   `assets/` if only that game uses it.
2. Add its name to `IMAGES` in the game's `game.cfg`.
3. Use the name in an `OBJECT_AT` line in the game's `main.s`.

A sheet of frames that are only drawn at full size, as overlays, goes in `IMAGES` as `name:64`, for frames 64 wide.
With `name:96+5` each frame gets every size, and 5 larger ones for when it is nearer than `Z_NEAR`: see `make_ladder.py`.

## Changing the player

`games/<name>/assets/player.png`: frames 48 wide, side by side, up to 15 colours and 0 transparent, with each frame's anchor in
`player.json`. `make_player.py` in the game's folder draws the present one. To use other artwork, replace both files; which frame
is shown when is in the game's `main.s`.

## Changing the racer's stages

`games/racer/make_stages.py` has the colours, horizon and scenery of each stage, and `track.s` its road and its time. The pictures are
drawn by `make_scenery.py`, by hand: `python3 games/racer/make_scenery.py cactus`. A stage may have 68K before packing, less where there is weather; the build says how much each one uses, and draws everything a little smaller if it is too much. Rome, Petra, India, the funfair and the advertisements are in `make_places.py`, and Venice, Monaco, Hong Kong, Greece, Route 66, the outback and the moon in `make_worlds.py`. What is in `SIDES` is turned to the road, and stands on that side of it only. Each picture is drawn twice: as an indexed one, for the route map and for `blocks.py`, and in `tones/` with all of its shades, from which
`make_stages.py` makes each size (`engine/tools/tones.py`). What is only seen at the start and finish is drawn by `make_ceremony.py`.

| To change | See |
|---|---|
| Where the road bends and climbs, and the time for each stage | `track.s`. The build checks that each stage starts and ends straight and flat |
| Where a tunnel, the storm, the fog or the roadworks are | The markers in `track.s` (`TUNNEL_3_AT`, `STORM_AT`, `FOG_AT`, `WORKS_AT` and so on) |
| Where the gateways are | `over_at` in `over.s` |
| What gateways look like | `blocks.py`. `python3 games/racer/blocks.py out.png` shows them all |
| What landmarks look like | `MONUMENTS` in `make_monuments.py`, which draws them: `HORIZON=120 ROAD_HEIGHT=80 python3 games/racer/make_monuments.py`. Set those two for this command only |
| Things for machines with more memory | `MORE` in `make_stages.py`, and `make_landmarks.py` |
| Colours during the storm, in the fog or in a tunnel | `look` in `make_stages.py` |
| The hidden stages, and how they end | `HIDDEN` in `make_stages.py`, and `hidden.s` |
| Rivals seen from the side | `RIVAL_TURNS` in `make_player.py`, drawn by `python3 games/racer/make_player.py turned`, and `TURNED_FROM` in `rivals.s` |
| Which place comes after which, and their names | `TREE` and `NAMES` in `make_stages.py`. A name has up to six letters. `python3 games/racer/make_map.py out.png` shows the route map |
| The kind of each fork | `fork_kinds` in `fork.s` |
| Where the bridges are, and what their towers and cables look like | `bridges` in `bridge.s`, and `BRIDGE_6_AT` and so on in `track.s` |
| The name and the logo | `LOGOS` in `make_panel.py`, and `LOGO_NOW` says which one is used. `word` draws the letters: two lines, each up to 96 pixels wide. It only knows the letters of these names. `python3 games/racer/make_panel.py /tmp out.png` shows them, with all the digits |
| The sea | `COAST` in `coast.s`: where it begins and ends in each stage, and how far from the road the water is. The kerbs' colours in `make_stages.py` are its colours, and `FLOATS` there says what is only seen on the water |
| How large things grow | `TILED_STEPS` in `make_stages.py`: up to which size they are drawn in tiles. `fine_order` in `finer.s`: which sizes in between are made first, `FINE_WORK` how fast |
| What lies on the road | `hazard_at` in `hazards.s`: distance from the start of the stage and x of each. `make_hazards.py` draws them, run by hand |
| The names in the first table of scores | `scores` in `scores.s` |
| The picture while it loads | `make_loading.py`: `python3 games/racer/make_loading.py out.png` draws it again and shows it. It has the logo that `LOGO_NOW` says. Another game can have one too: `assets/loading.png` and `loading.json`, see `make_loading_file.py` |
| Digits, letters and colours of the panels | `make_panel.py`. Where things are and how points are given: the top of `panel.s` |
| Less scenery on slow machines | `thin` in `stages.s` |
| The high scores at first, and how long a name may take | `scores` and `ENTRY_TIME` in `scores.s` |
| How strong the wind is | `gusts` in `storm.s` |

To look at a late stage, start a race without a time limit: see the options in README.md.

## Starting a game

Copy one of the folders in `games/`. `game.cfg` names the disk, the images, the floor (`road` or `checker`) and the backdrop (`alps` or `crags`). `main.s` sets
`OBJECTS`, includes `engine.s`, and provides what the top of `engine/src/engine.s` lists.

## Changing the music

`MUSIC` in a game's `game.cfg` names a ProTracker module (four channels, `M.K.`) and the two of its channels to play. The game uses the other two for
its own sounds. The racer's is `games/racer/assets/music.mod`, arranged by Mark from a
first version that `make_music.py` wrote. Open it in any tracker, change channels 1 and 2, save it there and build.

- Speed as you like, with `Fxx` up to `1F`. Tempo must be 125, the usual one: a tick is one fiftieth of a second.
- Effects 0 to 6, 9, A, B, C, D, F, E1, E2, E9, EA, EB and EC. The build names what it leaves out.
- It has to fit in chip memory with the pictures: the racer has room for about 15K of patterns and samples together on an A500 with 512K, and the present tune takes 11K. The build says how much is left.

The racer's other sounds are made by `games/racer/make_sounds.py`.
