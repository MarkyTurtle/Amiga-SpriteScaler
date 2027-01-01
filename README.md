# Amiga sprite scaler

A fast scaled-sprite engine for the Amiga 500 and up, in 68000 assembler, and the games being built with it. Speed matters more than accuracy:
every size of every image is made in advance, and each frame only picks sizes and draws them with the blitter.

| `games/racer` | `games/shooter` |
|---|---|
| ![Racer](docs/racer.png) | ![Shooter](docs/shooter.png) |
| **XMAS AI Slop - Racer**: in the style of Pole Position, Hang-On and OutRun | In the style of Space Harrier |
| Disk: `disk/Racer.adf` | Disk: `disk/Shooter.adf` |

Both start from their own boot block on a PAL Amiga with 512K of chip memory, and take over the whole machine: reset to leave. The racer is a complete race. The shooter is early: one can fly
through it, but there is nothing to shoot yet.

## What it can do

**The racer**

* Twenty-five places from the beach to the moon, in a tree with thirty-two ways through, as in OutRun. Three of them are hidden behind side roads
* Hills, bends, forks, tunnels, bridges, gateways to ride under, and up to eight rivals
* Rain, snow, falling blossom, ash, a sandstorm, fog and a thunderstorm
* Ice, oil, puddles, wet leaves, fallen rocks, sand and roadworks on the road
* Joystick or mouse, music and sound effects, high scores and options kept on the disk, a route map after each race
* **50HZ FAST or 25HZ RICH**: as smooth as possible, or half the pictures with much more to see. An option, at any time

**How it does it, on an Amiga 500 with 512K**

* **The road is drawn by the copper**: on each line it picks a row of a picture made in advance. Hills and bends cost no blitter time, and nothing has to be cleared
* **Two roads at once** at a fork: one by the copper, the other by the CPU in the front playfield, in colours that the copper matches on each line
* **Stages are loaded from the floppy disk while you ride.** Tracks are read, decoded, unpacked over themselves and given their masks a little in each frame, and the bike never stops
* **Scaled scenery without scaling**: up to 25 sizes of everything, made in advance, one blit each. Large things are drawn in tiles that are placed for the exact distance, so they grow without jumps, and with chip memory to spare the game makes the sizes in between itself while you ride
* **Dual playfield and three screens**, of which only what was drawn is cleared, by a chain of blitter interrupts
* **Six hardware sprites used six times over**: panels, timer, the bike in 15 colours, and the weather above it
* Horizon, fog, daylight at the end of a tunnel and the water under a bridge are nothing but colour changes by the copper
* Gateways and landmarks larger than any one picture, put together from blocks as they come nearer
* It looks at the machine and uses what is there: other memory, a faster processor, and on AGA machines faster fetching and sprites 64 pixels wide
* No operating system: a boot block and disk loader of its own, and the whole race in 512K
* Each build plays five races by itself and checks them

[How it works](HOW-IT-WORKS.md) explains each of these.

## The racer: XMAS AI Slop - Racer

(That is a joke between friends, for the time being. Its proper name is Into the Red.)

![Loading](docs/loading.png)

Press fire (or click the mouse), wait for the green lights, then:

| | Joystick in port 2 | Mouse in port 1 |
|---|---|---|
| Lean, which steers. The faster, the slower the bike leans over | Left, right | Sideways: the further from the middle, the further he leans |
| Throttle. Let go and it rolls on | Fire, or up | Left button |
| Brake | Second button, or down | Right button |

The title has START GAME and OPTIONS: up and down choose, fire takes it. While the high scores are there, fire starts a race too. The options:

| | |
|---|---|
| JOYSTICK or MOUSE | What the bike is ridden with. At first the joystick |
| FIRE GAS, FIRE BRAKE or AUTO GAS | With the joystick: fire is the throttle and the second button the brake; the other way round; or the throttle is always open and any button brakes, for a joystick with one |
| MOUSE SLOW, MID or FAST | With the mouse, in the same row: how far it has to be moved |
| TIME LIMIT or NO LIMIT | Without a limit the panel says FREE in place of SCORE, there are two dashes for the time, and the score does not count |
| ALL SOUND, NO MUSIC, MUSIC ONLY or NO SOUND | There is music only during the race |
| 50HZ FAST or 25HZ RICH | Rich: half as many pictures a second, and much more on each of them. See below |
| FLASHES ON or NO FLASHES | The lightning in the hidden stage in the night. Without flashes there is only the thunder |
| BACK | To the title |

Under them is what the game has found: the processor, the chips (OCS, ECS or AGA), chip memory, and slow memory ($C00000) or fast. If there are both, they take turns.

Up and down choose, and fire, left or right change. The mouse does the same, with its left button. They are kept on the disk with the high scores, if it is not write-protected: after BACK the title says SAVED or NOT SAVED!

![Options](docs/options.png)

`LOGO_NOW` in `games/racer/make_panel.py` brings the real logo back.

![The title](docs/title.png)

At the top of the screen are the score, the time left in large digits, and the time for this stage so far (SPLIT); at the bottom the speed, with its power band, and the stage. Shortly before a fork the names of the two places
are there, in place of the score and the split. The time flashes red for
the last ten seconds. Points: the distance, 1000 for each bike passed (lost again if it comes back past), 100 for each second left at a checkpoint, and 10000 for the finish.

Reach each checkpoint before the time runs out, and leave the disk in: the next stage loads while you ride.

![High scores](docs/scores.png)

After a race comes the route map, on which a small bike rides along the way that you took. It takes a few seconds to load. Fire skips it.

![Route map](docs/map.png)

The five best scores are on the disk. If yours is one of them, choose three letters: up and down change a letter, left and right move, fire goes on to the next. After the third they are saved, so the
disk (or the ADF, in an emulator) must not be write-protected: otherwise it says NOT SAVED, and the scores last until the machine is turned off.

### The stages

![Stages](docs/stages.png)

![The last row, and the moon](docs/stages2.png)

![The sea beside the road](docs/coasts.png)

The race is a tree, as in OutRun. It begins at the beach, and from each place there are two ways on, left and right. A race is six stages and the run to the finish, so it goes to six of the twenty-one places. There are thirty-two ways through. The fourth stage is always in the dark: Norway, London, the city or Hong Kong. The names in the game are shorter than some of these: MEADOW, ALPS, H.KONG.

And there is more than the names say. Shortly before the finish a side road leaves the main one, without a word about where it goes. Only who steers over the kerb takes it: to the left for those who came through Venice or Monaco, to the right for the others. It leads to one more stage with a finish of its own: the night after Venice and Monaco, the moon after the jungle and Greece, the lava after Route 66 and the outback. They are the three
question marks on the route map.

| | What is there |
|---|---|
| Beach | Along the sea, with the surf right beside the road, over a dune and a red bridge across the bay. Easy bends, and one S to learn on |
| Desert | Long fast sweepers. A sandstorm partway: thick haze, a side wind in gusts, and drifts on the road that slow the bike |
| Snow | Steep hills with bends hidden behind them, snow showers, and a tunnel through a mountain |
| India | Wide and quick, past elephants, stalls and pavilions, with one tight corner after another in the middle |
| City | Flat, with sharp corners one after another, and an underpass |
| Rome | Under one triumphal arch after another, always turning, with a lane closed by roadworks, and over the river |
| Petra | Winding through a canyon, between walls of red rock and temples cut into them |
| Japan | One bend flows into the next, under falling blossom, and over a bay |
| The Alps | Up to the pass round one hairpin after another, through the mountain, and down again |
| Autumn | Country roads over gentle hills, between fields of corn, barns, churches and maples |
| Egypt | Straight and fast past pyramids and temples, then between the dunes |
| London | Round one corner after another in the rain, and over the river |
| Jungle | Hardly ever straight, and hardly ever level. Rain |
| Norway | Beside the water of a fjord under the northern lights, and over it on a bridge |
| Meadows | Poppies, thatched cottages, windmills and balloons. Hills to jump over, most bends hidden behind them, and the sharpest of all |
| Venice | Between striped poles and palaces, round one corner after another, and over the lagoon |
| Monaco | A street race: tight corners between tyre walls and the harbour, a hairpin, and the tunnel |
| Hong Kong | Neon at night, up and down between the towers, past taxis, dragons and junks |
| Greece | By the sea and along the cliffs, round one bay after another, past white villages, windmills and a temple |
| Route 66 | Long, straight and very fast, past diners, wagons and a doughnut as big as a house |
| The outback | Fast sweepers over red dunes, with the great rock ahead |
| The finish | A funfair by the sea. Crowds, a podium, a cup, fireworks and a fanfare |
| The night | Hidden, on the left. Winding, up and down. A fog bank, then a thunderstorm: rain, a wet road, lightning and thunder. Do not stop there |
| The moon | Hidden, on the right from the middle of the tree. Over craters, past a base and a rocket, with the Earth in the sky. Somebody comes for you at the end |
| Lava | Hidden, on the right. Sharp bends over sharp crests, between volcanoes, in falling ash. Somebody is waiting at the end |

![Events](docs/events.png)

### On the way

* **Forks.** The road divides near the end of the first four stages, and each way leads to another place in the tree (`TREE` in `games/racer/make_stages.py`). The names at the top, LEFT and RIGHT, say where. There is a second kind,
  where the road goes straight on and another leaves it to one side: the one before the finish. `fork_kinds` in `fork.s` says which each stage has.

  ![Fork](docs/fork.png)

* **Rivals**, from four in the first stage to eight in the last. They take the inside line, lean, slow down for bends, give way to each other and pass a slow player. A touch is a wobble, a hard hit a crash.
  With 512K of other memory, those near the player are seen from the side they are on.
* **Everything beside the road** is drawn in perspective, from the rider's height. Signs, houses, cars and animals are turned towards the road, so each stands on one side only; trees and rocks can be on both. Some of the signs are for things that nobody can buy.
* **Handling.** Bends push the bike outwards, by their sharpness and the square of the speed, and more so in the wet. The tyre smokes, the grass is slow and bumpy. Every stage has a bend that nobody gets round at full speed.
* **Crashes** in three degrees, by speed: a knock, a slide, and over the top with the bike tumbling after.
* **Gateways** across the road, one kind for each place. Only on a fast machine: they are many images at once, and looked jumpy on an A500. One sees the inner sides of the legs, and what is above from below. The opening is wide enough, but riding into a leg is a crash.

  ![Gateways](docs/gateways.png)

* **The sea** right beside the road, with surf, and boats and windsurfers that sail along. It comes and goes at the beach, in Venice, Monaco, Greece and Norway.
* **Bridges** over water, with towers, cables and railings, in Rome, Japan, Norway and London, and by the beach, with waves going past on both sides. Nobody falls off, but riding past the end of the railing is a crash.

  ![Bridges](docs/bridges.png)

* **On the road:** ice in the snow, the Alps and Norway, oil in the city and wet leaves in autumn, on all of which the bike slides; puddles in the jungle, in London and in the night; and fallen rocks in Petra and between the volcanoes, which are a crash.
  There is always room to pass. In the rain the wheels throw up spray (on an A500 only at 25HZ RICH; puddles splash on any machine).

  ![Hazards](docs/hazards.png)

* **Signs** before sharp bends, more of them where the bike has to brake, and a banner at each checkpoint.
* **The clock.** If it runs out just before the line, the race goes on if the bike still rolls over it.
* The race is the same every time: everything beside and on the road depends on the distance alone.
* Sound: engines, with an echo in tunnels, tyres, crashes, thunder, the start and a fanfare, on two channels. The other two play a ProTracker module during the race, `games/racer/assets/music.mod`: bass and drums on one, a piano on the other.

### Which Amiga

The game looks at what there is, and shows more on a bigger machine. The title says what it found, such as `68000 512K`, `68000 512K+` (with other memory as well) or `68020 AGA 2M`:

| | Scenery | Gateways | Landmarks | Speed |
|---|---|---|---|---|
| 512K of chip memory only | Two sets in each stage. A little less at a time where it would be too slow | | | 50 frames a second mostly, with dips |
| And 512K of other memory | Two more kinds of things in each stage, and nearly twice as many sizes of all of them | | | The same, or a little better |
| A fast processor and enough memory, such as an A1200 | All of it | In every stage | In every stage | 50 frames a second, now and then a little less at gateways |

With the AGA chips the rain, the snow and the sand are all over the screen, and not only above the bike.

(The short run to the finish has neither gateways nor landmarks.) The gateways are built from small blocks that are used many times. The landmarks are turned to the road. This is all of them:

![Landmarks](docs/landmarks.png)

With **25HZ RICH** in the options there is twice the time for each picture, and it goes into what there is to see: up to 70 per cent more things beside the road on an A500, two and a half times as many on a fast machine, gateways that stand closer together there, and with 512K of other memory gateways and landmarks on an A500 as well (in place of the rivals from the side). The race itself is the same. It keeps to 25 pictures: on a ride through all twenty-one places an emulated A1200 was late with about ten of some 20,000, and an A500 with more memory with about forty.

![25HZ RICH](docs/rich.png)

The number after FPS is an average of the last 32 updates.

## The shooter

Fly left, right, up and down with the joystick in port 2. Fire starts. A checkerboard floor that is seen from any height, with strips and bands in alternating shades and different colours for each of four stages; trees, rocks,
floating boulders and enemy craft; and a pilot who banks, runs along the ground, casts a shadow, and is seen from the side he should be.

## More

* [HOW-IT-WORKS.md](HOW-IT-WORKS.md): a tour of the racer, one part after another
* [TODO.md](TODO.md): what is next, what has not been tested, ideas
* [BUILDING.md](BUILDING.md): how to build, change things or start a new game
* [engine/DESIGN.md](engine/DESIGN.md): the reasons, the sums and what it costs

## What is where

| | |
|---|---|
| `engine/src/` | Shared by every game. `engine.s` is the main loop and says what a game must provide |
| `engine/tools/` | Makes the image sizes, the floors and the tables; packs; places the program in memory; makes the disks |
| `engine/tests/` | Checks the drawing and floor code pixel by pixel, music, loading, unpacking, and that the disks boot |
| `games/<name>/` | One game: `main.s`, `game.cfg`, its own tests, and `assets/` for pictures only it uses |
| `assets/` | Pictures any game can use: indexed PNGs, 8 shared colours, colour 0 transparent |
| `disk/` | The disk images kept in the repo |

| `engine/src/` | |
|---|---|
| `objects.s` | Moving, depth sorting, choosing sizes |
| `draw.s` | Drawing and clearing with the blitter |
| `compose.s` | Large things made of several images |
| `floor.s`, `checker.s`, `copper.s` | The road, with bends and hills; the checkerboard, from any height |
| `backdrop.s` | Mountains and clouds on the horizon |
| `fetch.s` | On AGA machines the picture is fetched twice as fast |
| `player.s` | The player's character, in hardware sprites |
| `hud.s`, `font.i` | Text in hardware sprites. A game can have a panel of its own instead |
| `music.s` | A ProTracker module on two channels, which leaves the other two for sound effects |
| `boot.s`, `byteloader.i` | The boot block and the 4489_byteloader |
| `loading.s` | A picture while the game loads, with colours that move and a bar |
| `unpack_boot.s`, `startup.s` | The first thing the boot block starts: looks at the machine, unpacks the game and places it. Then the game's own start |
| `disk.s`, `disk_write.s`, `zx0.s`, `unpack.s` | Loading, saving and unpacking (ZX0, or LZ4) while a game runs |
| `display.s`, `input.s` | Triple buffering; joystick and mouse |
| `cull.s`, `cache.s`, `rotate.s` | Placeholders: each says what will go there |

| `games/racer/` | |
|---|---|
| `main.s` | The bike: steering and speed |
| `controls.s` | Joystick, mouse, and the options on the title |
| `track.s` | The road of every stage, as data, and the times |
| `stages.s` | From stage to stage: loading, colours, scenery |
| `fork.s` | Forks, the second road, and which place comes next |
| `map.s`, `make_map.py` | The route map after a race, and what the title says about the machine |
| `rivals.s`, `crash.s`, `smoke.s` | The other bikes, crashes, tyre smoke and spray |
| `hazards.s`, `make_hazards.py` | Ice, oil, puddles, leaves and rocks on the road |
| `panel.s`, `make_panel.py` | Score, times and speed, and the logo, in hardware sprites with copper colours |
| `scores.s` | The best scores: the table, entering a name, saving |
| `weather.s`, `storm.s`, `fog.s` | Rain, snow and sand in the sprites; the sandstorm; fog and lightning |
| `wide.s` | On AGA machines: the bike in one pair of wide sprites, and weather over the whole screen in the others |
| `tunnel.s`, `bridge.s`, `works.s`, `over.s` | Tunnels, bridges, roadworks, gateways |
| `ceremony.s`, `sound.s` | Start, banners, signs and finish; sounds |
| `make_stages.py` | What each place looks like, the tree they are in, and the packing of it all |
| `make_scenery.py`, `make_places.py`, `make_landmarks.py`, `make_monuments.py`, `make_worlds.py`, `blocks.py` | The pictures beside the road; the landmarks; what gateways are built from |
| `make_player.py`, `make_ceremony.py`, `make_sounds.py` | The bikes and riders, the start and finish, the sounds |
| `make_loading.py` | The picture that is there while the game loads |
| `test_*`, `play_race.py` | Tests: see BUILDING.md |
