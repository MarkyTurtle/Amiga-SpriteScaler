# To do

Kept up to date as the project goes on.

## Next

1. [ ] **Test on a real Kickstart** (Mark, WinUAE): both disks, with hills and height, on an A500 with
   512K and 1MB, and an A1200
2. [ ] **Racer: a car.** The player's car at the bottom of the screen, leaning into bends. Too wide for the hardware sprites that
       are left, so drawn like the other objects
3. [ ] **Racer: rivals**, with their own speeds, and collisions with them and the scenery

## Engine

- [x] Ladder of image sizes, table-driven drawing with clipping, clearing only what was drawn, double buffering
- [x] Dual playfield: objects in front, floor behind
- [x] Floor: road with bends, and checkerboard, in four colours with the copper
- [x] HUD in hardware sprites: score at the top, titles in the middle, a line at the bottom
- [x] Hills on both floors, with objects hidden beyond a brow
- [x] Camera height, and a horizon that moves
- [x] Faster floor: both bands in the bitmap, so that few colours change
- [ ] Steady 50 frames a second on an A500: culling, or less work per line of floor
- [ ] Sky colours that follow the horizon. On a steep climb the pale far ground meets dark sky
- [ ] Culling (`cull.s`): 16 x 16 cell grid, near-to-far pass, skip what is hidden
- [ ] Structures (`compose.s`): buildings and rock formations made of several cached images
- [ ] Rotation (`rotate.s`): exact positions, images at 16 angles
- [ ] Run-time cache (`cache.s`): sizes and angles made when needed, for sets too big to hold
- [ ] A picture logo in the middle panel: 96 pixels wide in 3 colours, or 48 in 15 with attached sprites
- [ ] High-score table: 5 rows of 12 characters fit the middle panel (`1 MAG 001234`); saving it to disk
- [ ] Background: distant hills or clouds that move sideways with the bends
- [ ] Sound effects and music
- [ ] Experiment: near-to-far drawing with a one-plane screen mask, measured against culling

## Racer

- [x] Bending, hilly road, steering, speed, scenery beside the road
- [ ] Player's car, rivals, collisions
- [ ] Bends pull the car outwards; the grass slows it down
- [ ] A track: bends, hills, scenery and start line as data, not a fixed pattern. Laps, times, qualifying

## Shooter

- [x] Checkerboard, flying left, right, up and down, floating rocks
- [x] The view changes with height, and the horizon sinks
- [x] Ground that swells and dips
- [ ] Player
- [ ] Shots, enemies in formation, enemy fire
- [ ] Shadows on the ground, so that height can be judged

## Not tested yet

- A real Kickstart, or hardware. So far only FS-UAE with the AROS ROM: racer on an A500 with 1MB and an A1200, shooter on the
  A500
- An A500 with 512K. AROS itself leaves too little memory there to try. The racer needs about 255K of chip memory and 60K of any kind,
  the shooter 40K less

## Known limits

- On an A500, both games run at 50 frames a second most of the time, with some frames at 25: more often in the shooter. An
  A1200 is steady
- A hill curves evenly from the camera to the horizon, so there is one brow or dip in view at a time. The same goes for bends
- PAL only. Starts from the Shell or a boot disk, not from a Workbench icon
- All images share one 8-colour palette
- Overlapping images are cleared twice where they overlap
- The floor's background colour shows in the border at each side of the screen, but the road and checks stop at its edge
- An object straight ahead disappears at full size when it reaches the camera
