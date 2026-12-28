# To do

Kept up to date as the project goes on.

## Next

1. [ ] **Steady 50 frames a second on an A500**. The shooter is there; the racer misses about 650 updates in a race of 12,000, most of
   them in the last stages, with seven or eight rivals
2. [ ] **Racer: balance**: the times, bends and rivals of the seven stages, by playing them

## Ideas for the racer, not decided yet

- [ ] More memory. The boot block already reports it. With 512K of any other kind, code, tables and variables (about 86K) can leave chip memory. With 1M of chip memory: more
      kinds of scenery in a stage, and bigger music. A plain 512K machine keeps the game as it is
- [ ] Compressed stages. With zlib the seven sets are 10K to 18K instead of 50K to 84K, so a disk would hold many more, and they would load sooner
- [ ] A theme is art; the season, the time of day and the weather are mostly colours. So one theme can be several stages
- [ ] Themes: Welsh mountains in the rain, Alpine pass, Japan in blossom, Monaco harbour, Route 66, Norway under northern lights, Egypt, Brazilian jungle, Iceland, autumn in New England,
      London at night, the Australian outback
- [ ] Rain and snow in hardware sprites. The six that show the bike are unused between the score and the top of the bike, and can be used several times on the way down
- [ ] Fog (a shorter haze, and nothing drawn beyond it), lightning (a flash of colours), a wet road (colours, less grip)
- [ ] Hazards: closed lanes with cones and signs, oil, puddles, ice, fallen rocks, animals, slow traffic, side wind. Rivals have to avoid them too
- [ ] Bridges over water and causeways, with a barrier in place of grass; tunnels

## Engine

- [x] Ladder of image sizes, table-driven drawing with clipping, clearing only what was drawn, triple buffering
- [x] Dual playfield: objects in front, floor behind
- [x] Floor: road with bends, and checkerboard, in four colours with the copper
- [x] Own boot block and loader: the whole machine is the game's, and the racer fits a 512K A500
- [x] Loading in the background while a game runs
- [ ] A loading picture: the screen is black for 20 seconds or more
- [ ] Compressed files (ZX0, as in infinitedreams), for quicker loading and more on a disk
- [ ] Use other memory, where there is some, for tables and the run-time cache
- [x] HUD in hardware sprites: score at the top, titles in the middle
- [x] The player in hardware sprites: 48 pixels wide, 15 colours, any number of frames
- [x] Clearing from the blitter's interrupt, while the CPU does something else
- [x] Hills on both floors, with objects hidden beyond a brow
- [x] Camera height, and a horizon that moves
- [x] Faster floor: both bands in the bitmap, so that few colours change
- [ ] Sky colours that follow the horizon. On a steep climb the pale far ground meets dark sky
- [ ] Culling (`cull.s`): 16 x 16 cell grid, near-to-far pass, skip what is hidden
- [ ] Structures (`compose.s`): buildings and rock formations made of several cached images
- [ ] Rotation (`rotate.s`): exact positions, images at 16 angles
- [ ] Run-time cache (`cache.s`): sizes and angles made when needed, for sets too big to hold
- [ ] A picture logo in the middle panel: 96 pixels wide in 3 colours, or 48 in 15 with attached sprites
- [ ] High-score table: 5 rows of 12 characters fit the middle panel (`1 MAG 001234`); saving it to disk
- [x] Backdrop: mountains and clouds, turning with the bends and moving with the player
- [ ] Clouds that drift on their own
- [x] The racer's first sounds: starting lights, a crowd, fireworks and a fanfare
- [x] A ProTracker module player, on two channels
- [ ] Music for the racer: `games/racer/assets/music.mod` is empty
- [x] The racer: engines, tyres, crashes, bumps, grass, checkpoints
- [ ] Music and sounds for the shooter
- [ ] Different music for each stage or for the title: needs memory
- [ ] Experiment: near-to-far drawing with a one-plane screen mask, measured against culling

## Racer

- [x] Bending, hilly road, steering, speed, scenery beside the road
- [x] Motorcycle and rider, leaning into bends, with a brake light
- [x] Lower camera
- [x] Grand Prix bikes, a higher top speed and a narrower track
- [x] Smoke from the back tyre in sharp bends
- [x] A power curve, rolling on without throttle, and slower leaning at high speed
- [x] Out of time, but the race goes on if the bike still rolls over the line
- [x] Crashes into the scenery, in three degrees by speed: a knock, a slide, and over the top
- [x] Rivals: from four in the first stage to eight in the last, taking the inside line and leaning in bends, giving way to each other, passing a slow player. Each has its own pace, and some are nearly as fast as the player. A touch is a wobble, a hard hit a crash
- [ ] Rivals in more colours; race positions; rivals that fall off too
- [x] The wheel turns
- [x] Leaning and steering depend on the speed, and the bike stands upright when it stops
- [ ] The bike pitches over hills
- [x] Bends push the bike outwards, by their sharpness and the square of the speed
- [x] The grass slows it down, and is bumpy
- [x] The track is data: sections with a length, a bend and a hill, that depend only on distance
- [x] The car moves in steps of a fiftieth, so it handles the same at any frame rate, and every race starts the same
- [x] A race through six stages and a finish, each with its own look, scenery and road, against the clock, with checkpoints
- [x] A start with a banner and traffic lights
- [x] A finish with crowds, a podium, a cup, fireworks and a fanfare
- [x] Different scenery in each half of a stage
- [x] A bend or an S in every stage that nobody gets round at full speed
- [x] Back to the middle of the road after a crash
- [ ] Best times. Position in the race
- [x] Chevron signs before sharp bends, on the outside: three, or five where the bike has to brake
- [x] A banner at each checkpoint
- [x] Two shades of tarmac, and lane lines of different colours or none, from stage to stage
- [x] A fork near the end of the first three stages, with a choice of the next: eight ways through the race. The second road is on the front playfield
- [x] Two kinds of fork, chosen for each stage in `fork_kinds`: the road splits down the middle and both halves bend away, or a branch leaves it to one side
- [ ] The fork runs at about 25 frames a second for half a second where the two roads part
- [ ] Recorded races: store the joystick for each fiftieth, and play it back

## Shooter

- [x] Its own pictures: tall tree, bush, floating boulder, ground rock and enemy craft, drawn by `games/shooter/make_art.py`
- [x] Checkerboard, flying left, right, up and down, floating rocks
- [x] The view changes with height, and the horizon sinks, but much less than the pilot climbs
- [x] Smaller checks near the ground, so that they are not huge at the front of the screen
- [x] Strips and bands in alternating shades, as in Space Harrier, with different colours for each of four stages
- [x] Mountains on the horizon
- [ ] A sky and mountains in different colours for each stage
- [x] Flying low, close to the ground
- The ground is flat, by choice
- [x] The pilot: flies, banks, and runs along the ground
- [x] The pilot is turned towards the vanishing point, from five viewpoints
- [ ] The same for height: seen more from below when high. About 75K is free on a 512K A500, so this needs fewer frames or compression
- [ ] The craft fly: formations, and banking as they turn. For now they hang in the air
- [ ] Shots, collisions, enemy fire
- [x] The pilot's shadow
- [ ] Shadows under the craft and boulders, so that their height can be judged

## Not tested yet

- Real hardware, and an A1200 in WinUAE. Tested so far: an A500 in WinUAE (Mark, 26 December 2026), and an A500 with 512K and
  an A1200 in FS-UAE with the AROS ROM
- 68040 and 68060

## Known limits

- On an A500 the shooter is almost always at 50 frames a second; the racer still drops to 25 now and then when large objects are near. No slow
  frames seen on an A1200
- A hill curves evenly from the camera to the horizon, so there is one brow or dip in view at a time. The same goes for bends
- PAL only. Runs only from its own boot disk, not from a hard disk or Workbench
- All of a game's images share one 8-colour palette
- Overlapping images are cleared twice where they overlap
- The floor's background colour shows in the border at each side of the screen, but the road and checks stop at its edge
- Objects stop growing at full size, and one straight ahead disappears when it reaches the camera. Larger masters would help
