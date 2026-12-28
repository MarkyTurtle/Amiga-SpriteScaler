# Amiga sprite scaler

A fast scaled-sprite engine for the Amiga 500 and up, and the games being built with it. Speed matters more than accuracy:
every size of every image is made in advance, and each frame only picks sizes and draws them with the blitter.

| `games/racer` | `games/shooter` |
|---|---|
| ![Racer](docs/racer.png) | ![Shooter](docs/shooter.png) |
| In the style of Pole Position and Hang-On | In the style of Space Harrier |
| Disk: `disk/Racer.adf` | Disk: `disk/Shooter.adf` |

The racer's start, its six stages and the finish:

![Stages](docs/stages.png)

The road forks near the end of the first four stages, and each way leads somewhere else. The names at the top say where. There are sixteen ways to the finish, and each leaves out
one place:

![Fork](docs/fork.png)

The engine has another kind too, where the road goes straight on and a second one leaves it to the left or right. `fork_kinds` in `games/racer/fork.s` says which kind each stage has:

![Branch](docs/branch.png)

Wales, where it rains, the road is wet and a lane is closed; and snow showers in the snow:

![Wales](docs/wales.png)

A tunnel through a mountain in the snow, and an underpass in the city. The front playfield is a mask over the road, all rectangles filled by the blitter
(`games/racer/tunnel.s`):

![Tunnel](docs/tunnel.png)

And a sandstorm that builds and clears partway through the desert, with side wind and drifts on the road (`games/racer/storm.s`):

![Storm](docs/storm.png)

The twilight stage has a fog bank, and then a thunderstorm (`games/racer/fog.s`). It flashes twice for each strike of lightning, with seconds between them:

![Twilight](docs/twilight.png)

Gateways stand across the road. They, and the landmarks beside it, are built from a few small blocks that are used many times (`games/racer/blocks.py`, `engine/src/compose.s`):

![Gateways](docs/gateways.png)

Machines with more memory show more. With 512K of expansion memory there are two more kinds of things beside the road in each stage, and a gateway in every stage: a plain A500 has them in
the desert, the snow and on the beach. A fast machine, such as an A1200, has a landmark in each as well. All of them, as built from their blocks:

![Landmarks](docs/landmarks.png)

Signs before the sharp bends, and a banner at each checkpoint:

![Signs](docs/signs.png)

Joystick in port 2. Racer: wait for the green lights, then left and right lean, up is faster, down brakes. Brake for the sharpest bends; reach each checkpoint before the time runs out, and leave the disk in. For testing, hold the joystick down (backwards) while pressing fire on the title: then there is no time limit, and fire moves the bike on by part of a stage. Shooter: fly left, right, up
and down. Fire starts. The
games take the whole machine: reset to leave. Both are early: there is nothing to shoot yet.

* [TODO.md](TODO.md): what is next, what has not been tested, ideas
* [BUILDING.md](BUILDING.md): how to build, add an image or start a new game
* [engine/DESIGN.md](engine/DESIGN.md): how the engine works and what it costs

## What is where

| | |
|---|---|
| `engine/src/` | Shared by every game. `engine.s` is the main loop and says what a game must provide |
| `engine/tools/` | Makes the image sizes, the floors and the tables; places the program in memory; makes the disks |
| `engine/tests/` | Checks the drawing and floor code pixel by pixel, and that the disks boot |
| `games/<name>/` | One game: `main.s`, `game.cfg`, its own tests, and `assets/` for pictures only it uses. The racer's track is `games/racer/track.s` |
| `assets/` | Pictures any game can use: indexed PNGs, 8 shared colours, colour 0 transparent. Placeholders, used by the racer |
| `disk/` | The disk images kept in the repo |

| `engine/src/` | |
|---|---|
| `objects.s` | Moving, depth sorting, choosing sizes |
| `draw.s` | Drawing and clearing with the blitter |
| `floor.s`, `checker.s`, `copper.s` | The road, with bends and hills; the checkerboard, from any height |
| `boot.s`, `byteloader.i` | The boot block and the 4489_byteloader |
| `backdrop.s` | Mountains and clouds on the horizon |
| `player.s` | The player's character, in hardware sprites |
| `hud.s`, `font.i` | Text in hardware sprites |
| `music.s` | A ProTracker module on two channels, which leaves the other two for sound effects |
| `display.s`, `input.s`, `startup.s` | Triple buffering, joystick, starting up |
| `cull.s`, `cache.s`, `compose.s`, `rotate.s` | Placeholders: each says what will go there |
