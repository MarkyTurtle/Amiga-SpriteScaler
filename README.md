# Amiga sprite scaler

A fast scaled-sprite engine for the Amiga 500 and up, and the games being built with it. Speed matters more than accuracy:
every size of every image is made in advance, and each frame only picks sizes and draws them with the blitter.

| `games/racer` | `games/shooter` |
|---|---|
| ![Racer](docs/racer.png) | ![Shooter](docs/shooter.png) |
| In the style of Pole Position and Hang-On | In the style of Space Harrier |
| Disk: `disk/Racer.adf` | Disk: `disk/Shooter.adf` |

Joystick in port 2. Racer: left and right steer, up and down change speed. Shooter: fly left, right, up
and down. Fire starts, the left
mouse button leaves. Both are early: there is scenery to move through, but nothing to race or shoot yet.

* [TODO.md](TODO.md): what is next, what has not been tested, ideas
* [BUILDING.md](BUILDING.md): how to build, add an image or start a new game
* [engine/DESIGN.md](engine/DESIGN.md): how the engine works and what it costs

## What is where

| | |
|---|---|
| `engine/src/` | Shared by every game. `engine.s` is the main loop and says what a game must provide |
| `engine/tools/` | Makes the image sizes, the floors, the tables and the disks |
| `engine/tests/` | Checks the drawing and floor code pixel by pixel |
| `games/<name>/` | One game: `main.s`, `game.cfg`, and `assets/` for pictures only it uses |
| `assets/` | Pictures any game can use: indexed PNGs, 8 shared colours, colour 0 transparent. Placeholders for now |
| `disk/` | The disk images kept in the repo |

| `engine/src/` | |
|---|---|
| `objects.s` | Moving, depth sorting, choosing sizes |
| `draw.s` | Drawing and clearing with the blitter |
| `floor.s`, `copper.s` | The road and the checkerboard: bends, hills, height |
| `hud.s`, `font.i` | Text in hardware sprites |
| `display.s`, `input.s`, `startup.s` | Double buffering, joystick, taking over from AmigaDOS and handing back |
| `cull.s`, `cache.s`, `compose.s`, `rotate.s` | Placeholders: each says what will go there |
