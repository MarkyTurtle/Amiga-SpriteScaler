# To do

Kept up to date as the project goes on.

## Next

1. [ ] **Steady 50 frames a second on an A500**. The shooter is there. A race of six stages is about 12,000 updates. On an emulated A500 with chip memory only 560 of them are late, 80 at the start line and 70 at the
   finish, where nothing moves; with 512K of other memory 210, and 60 of those at the start line; on an A1200 120. What is left on an A500: bridges (20 to 50 each), forks, rain, and the start of a stage. Setting up
   the road takes 30,000 of the 140,000 cycles there are, which is the most of anything
2. [x] **25HZ RICH**, an option: half as many pictures and much more on them (`rich.s`).
3. [x] **Large things grow smoothly**: tiles (`draw_tiled`), and more sizes made in spare chip memory (`finer.s`)
4. [ ] **The ideas below**, one after another. Hazards, spray and the echo in tunnels are done. Next weather to suit each place, race positions and best times, other bridges
5. [ ] **Racer: balance**: the times, bends and rivals of the twenty-one places, the finish and the three hidden stages, by playing them

## Last, when the rest is done

- [ ] The real name and logo again, in place of XMAS AI Slop - Racer: `LOGO_NOW` in `make_panel.py`, `make_loading.py` run again, README; and names for the first table of scores in place of TTE (`scores.s`)
- [ ] **A version for AGA machines** (A1200, A4000), as a disk of its own from the same source: 15 colours for everything in front of the road in place of 7, and twice as many sizes, so that things grow more
      smoothly. Needs four planes in front (`PLANES`), pictures quantised to 15 colours, and more disk or tighter packing
- [x] A less cartoonish look with 7 colours: light and shade, mixed colours and no outlines (`tones.py`)

## Ideas for the racer, not decided yet

- [x] Rome, Petra and India, in place of the valley, twilight and the volcanoes. Those last two are hidden stages now, behind side roads before the finish, with the moon since, each with an end of its own (`hidden.s`)
- [x] A bright finish: a funfair by the sea. Fields of corn in autumn
- [x] Everything beside the road in perspective, and signs, houses, cars, stalls and animals turned to the road (`SIDES`), and advertisements for things that nobody can buy
- [x] Rivals near the player seen from the side, with 512K of other memory. A plain A500 has no room for them
- [ ] The same for rivals that lean
- [x] Perspective for landmarks and gateways too
- [x] Rivals far away go over into the mist, where there is any and memory for it (`misty_rivals`)
- [x] 25HZ RICH stays at 25: less extra scenery, stages unpacked while there is nothing else to do, and a wider row of gateways in Japan on an A500. What is left is a late picture here and there
- [ ] Rivals from the side on a fast machine with only 512K of other memory: the landmarks have taken the room for them
- [x] The same shading for the rivals, the podium, the official and the crowds, who are turned to the road as well
- [x] Music during the race only, and an option without it
- [ ] Music on a third channel, that gives way to the other sounds

- [x] With other memory (a 512K expansion, say) code, tables and variables move there, and 70K of chip memory is spare. With 1M of chip memory 512K is (`spare_chip`)
- [x] More scenery in each stage where there is memory for it, and if the machine is fast too a large landmark, and gateways
- [ ] Bigger music: about 48K of chip memory is left on an A500 with a 512K expansion, now that it does not load the blocks for gateways, and 12K on a fast machine with as much, and more than 400K with 1M of chip memory
- [x] The picture fetched 32 pixels at a time on AGA machines (`fetch.s`)
- [ ] Rows of gateways on an A1200 without fast memory: 46 to 50 frames a second, 41 to 44 in Japan's avenue
- [ ] Fast machines hardly drop a frame: more scenery at a time, and more rivals
- [x] Packed stages: 14K to 28K on the disk instead of 50K to 84K, one straight after another. 140K of the disk is free, and they load three to five times sooner
- [x] The places are a tree, as in OutRun: six rows, twenty-one places (`TREE` in `make_stages.py`)
- [x] A route map after a race: a picture of the tree, with a bike that rides along the way taken (`map.s`, `make_map.py`). It loads in the background
- [x] A sixth row: six more places, made possible by ZX0. 57K of the disk is left, and 1.6K of a plain A500's memory: one more place would fit on the disk, or two small ones
- [ ] A theme is art; the season, the time of day and the weather are mostly colours. So one theme can be several stages
- [x] Welsh mountains in the rain
- [x] Japan in blossom, and an Alpine pass
- [x] Egypt, Norway under northern lights, volcanoes, the jungle, London and New England in autumn
- [x] More themes: Venice, Monaco, Hong Kong, Greece, Route 66 and the outback, and the moon as a third hidden stage, where a saucer comes for the rider
- [x] Rain and snow in hardware sprites, above the bike; less grip in the rain
- [x] Mist where it rains or snows: over the road, the hills and the sky, and what stands beside the road is paler the further away it is (`MIST`)
- [ ] The same for the rivals, the signs before bends and the banners: they are shared by all stages
- [x] Spray from the wheels in the rain, and from puddles (`smoke.s`)
- [x] On AGA machines, sprites 64 pixels wide: one pair for the bike, and four for rain, snow and sand over the whole screen (`wide.s`)
- [x] Weather that changes within a stage: a sandstorm in the desert, with side wind and drifts on the road. A stage can have a second set of colours, changed to slowly or at once
- [ ] Weather to suit each place. It could come and go within a stage, not only between them:
      - snow: a blizzard, with a short view and ice on the road
      - city: rain at night, with the lights reflected in the road
      - beach: a sea wind with palm leaves in it, or a tropical downpour
      - meadows: a summer shower, then a rainbow; autumn leaves
- [x] Fog, and a thunderstorm with rain, lightning and thunder, in the hidden stage in the night
- [x] A setting that turns the lightning's flashes off
- [x] Roadworks: a lane closed with cones and barriers. The rivals move over
- [x] Hazards: oil, puddles, ice, leaves and fallen rocks (`hazards.s`). Rivals ride round the rocks
- [ ] Hazards that move: animals and slow traffic
- [ ] A sign before a hazard
- [x] The sea beside the road in Venice, Monaco, Greece and Norway as well. It comes and goes, with boats, yachts, gondolas and a windsurfer on it
- [x] What floats sails along (`coast_sail`)
- [ ] The sea for the finish as well, perhaps. Hong Kong and Japan stay as they are
- [x] The fourth stage is always one by night or at dusk
- [x] The race begins at the beach, with the sea beside the road (`coast.s`). The meadows, repainted, are in its old place
- [x] Changing between 50 and 25 Hz on the title spoilt the scenery on machines that make sizes in between: what they had made was written over
- [x] Waves under the bridges, on both sides of the road
- [x] Bridges over water, with a railing in place of grass: in Rome, Japan, Norway and London, and by the beach
- [ ] Other kinds of bridge: a causeway just above the water, an iron railway bridge, a wooden one in the jungle
- [ ] Bridges at 50 frames a second on an A500: 37 to 47 now, for three seconds. A slow machine has plainer towers
- [x] Tunnels: through a mountain in the snow, and under the city. Riding into the wall beside the mouth is a crash
- [x] An echo in the tunnels: the engine's sound again, a little later

## Engine

- [x] More memory: frames of the player without the empty lines above them (12K), and the far rows of the road half as wide (8K)
- [ ] More still, if it is needed: a smaller `SET_SIZE` (the scenery of the fullest places a little smaller), or fewer of the five largest sizes of the rivals (30K)
- [x] Smooth hills: over ninety shapes, a line apart at the horizon, that start and end slowly
- [x] The processor (from Kickstart), the chips and the memory, on the title
- [x] Smaller hill tables: how many lines show each row, instead of which row each line shows. That freed 4K on a 512K A500, which is in use again
- [x] Ladder of image sizes, table-driven drawing with clipping, clearing only what was drawn, triple buffering
- [x] Dual playfield: objects in front, floor behind
- [x] Floor: road with bends, and checkerboard, in four colours with the copper
- [x] Own boot block and loader: the whole machine is the game's, and the racer fits a 512K A500
- [x] Loading in the background while a game runs
- [x] A loading picture, with colours that move and a bar (`loading.s`, `make_loading.py`). The screen is black for 3 to 4 seconds before it, in place of 11
- [x] Everything on the disk is packed (LZ4 for the program, ZX0 for the stages; both can stop and go on)
- [x] Other memory, where there is some, for code, tables and variables
- [x] HUD in hardware sprites: score at the top, titles in the middle
- [x] The player in hardware sprites: 48 pixels wide, 15 colours, any number of frames
- [x] Clearing from the blitter's interrupt, while the CPU does something else
- [x] Hills on both floors, with objects hidden beyond a brow
- [x] Camera height, and a horizon that moves
- [x] Faster floor: both bands in the bitmap, so that few colours change
- [ ] Sky colours that follow the horizon. On a steep climb the pale far ground meets dark sky
- [ ] Culling (`cull.s`): 16 x 16 cell grid, near-to-far pass, skip what is hidden
- [x] Structures (`compose.s`): things made of several cached images, each used many times, that grow smoothly although images come in steps. The racer's gateways and landmarks
- [ ] Rotation (`rotate.s`): exact positions, images at 16 angles
- [ ] Run-time cache (`cache.s`): sizes and angles made when needed, for sets too big to hold
- [x] Racer: a name and a logo, Into the Red, in sprites over the road; a panel with score, large timer, split, power band, digital speed and stage, with copper colours. Score and split, with the words above them, are in the letters of the high scores
- [x] High-score table with initials, saved to the disk
- [x] Backdrop: mountains and clouds, turning with the bends and moving with the player
- [ ] Clouds that drift on their own
- [x] The racer's first sounds: starting lights, a crowd, fireworks and a fanfare
- [x] A ProTracker module player, on two channels
- [x] Music for the racer: bass, drums and a piano on two channels (`make_music.py`). 2.5K are left on a 512K A500
- [x] The racer: engines, tyres, crashes, bumps, grass, checkpoints
- [ ] Music and sounds for the shooter
- [ ] Different music for each stage or for the title: needs memory
- [ ] Experiment: near-to-far drawing with a one-plane screen mask, measured against culling

## Racer

- [x] A mode without a time limit: one of the options
- [x] Fire is the throttle and a second button the brake; the mouse; START GAME and OPTIONS on the title (`controls.s`)
- [x] More options: sound, how quick the mouse is, a choice of buttons, no flashes. They are kept on the disk with the high scores
- [x] The road beyond a tunnel can be seen through its far end, and the road in it through its mouth
- [x] The road in one pass, from rows straight to lines, and a horizon 4 lines lower. Over a race an A500 with chip memory only misses 633 updates instead of 1745 (about 700 with the new panel, and 640 since the tunnels are drawn faster)
- [x] Work that can wait, such as unpacking the next stage, is put off when an update is behind, and made up for later (`spare_time` in `display.s`)
- [x] Two of the thirteen places beside the road stay empty if there is chip memory only. A little less scenery on slow machines in the snow, on the beach, in the city, twilight and most of the newer places (`thin` in `stages.s`)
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
- [x] A race through five stages and a finish, each with its own look, scenery and road, against the clock, with checkpoints
- [x] A start with a banner and traffic lights
- [x] A finish with crowds, a podium, a cup, fireworks and a fanfare
- [x] Different scenery in each half of a stage
- [x] A bend or an S in every stage that nobody gets round at full speed
- [x] Back to the middle of the road after a crash
- [ ] Best times. Position in the race
- [x] Chevron signs before sharp bends, on the outside: three, or five where the bike has to brake
- [x] A banner at each checkpoint
- [x] Two shades of tarmac, and lane lines of different colours or none, from stage to stage
- [x] A fork near the end of the first four stages, with a choice of the next: sixteen ways through the race. The second road is on the front playfield
- [x] Two kinds of fork, chosen for each stage in `fork_kinds`: the road splits down the middle and both halves bend away, or a branch leaves it to one side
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

## Future games on this engine

Games of our own, with their own names, pictures, tracks and music, each inspired by the kind of game that is named. What each would need that is not there yet:

On the racer's engine:

- [ ] In the manner of **Pole Position II**: a racing car on closed circuits, with a qualifying lap and a choice of tracks. Laps, and grid places
- [ ] **Buggy Boy**: a buggy off the road, with gates and flags for points, logs and rocks to jump from, and two wheels in the air. Jumps, things to pick up
- [ ] **OutRun**: an open car, traffic and a choice of roads. The tree, the forks and the route map are there. Slow traffic, a wide car in the sprites
- [ ] **Chase HQ**: catch a car before the time is up, and ram it until it stops. Traffic, a rival with damage, turbo
- [ ] **RoadBlasters**: an armed car, with fuel to collect. Shots, turrets and mines, a fuel gauge. Shots would be shared with the shooter
- [ ] **Enduro Racer**: a motocross bike with jumps and wheelies. The rider is there. Jumps, rough ground
- [ ] **Big Run**: a desert rally in stages, with dunes, ruts and other cars. Sandstorms and hills are there

On the shooter's engine:

- [ ] **Space Harrier**: a flying figure over a checkerboard. That is what the shooter is now. Shots, formations, a large enemy at the end of each stage
- [ ] **Buck Rogers**: a space ship over a planet, between pylons, then in space. Gates to fly through, a floor that can be left behind
- [ ] **After Burner**: a jet seen from behind, with locked missiles and a horizon that rolls. The rolling horizon is the hard part: the floor's rows cannot be turned
- [ ] **Thunder Blade**: a helicopter between towers and through canyons, partly seen from above. Large solid scenery on both sides, a second kind of view

What several of them share, and so is worth doing first: things that can be hit and shot, jumps, slow traffic, and a wide vehicle in the sprites.

## Not tested yet

- Real hardware. Tested so far: an A500 and an A1200 in WinUAE (Mark, 28 December 2026), and both in FS-UAE with the AROS ROM. FS-UAE gives an A500 with that ROM 512K
  of other memory, whatever it is told, which makes the game faster than on a real one with chip memory only: measure with that ignored
- 68040 and 68060

## Known limits

- On an A500 the shooter is almost always at 50 frames a second; the racer still drops to 25 now and then when large objects are near. No slow
  frames seen on an A1200
- On a real A1200 the wide fetches of `fetch.s` have not been seen yet, only in FS-UAE
- A hill curves evenly from the camera to the horizon, so there is one brow or dip in view at a time. The same goes for bends
- PAL only. Runs only from its own boot disk, not from a hard disk or Workbench
- All of a game's images share one 8-colour palette
- Overlapping images are cleared twice where they overlap
- On the older chips (OCS) the floor's background colour shows in the border at each side of the screen, but the road and checks stop at its edge. ECS and AGA keep the border black
- Objects stop growing at full size, and one straight ahead disappears when it reaches the camera. Larger masters would help
