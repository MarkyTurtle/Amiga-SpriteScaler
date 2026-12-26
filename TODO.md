# To do

In the order they are planned:

- [x] Ladder generator, table-driven drawing with clipping, clearing only what was drawn, double buffering
- [ ] **Culling** (`src/cull.s`): 16 x 16 cell grid, near-to-far pass, skip what is hidden
- [ ] **Structures** (`src/compose.s`): buildings and rock formations made of several cached images
- [ ] **Rotation** (`src/rotate.s`): exact positions, images at 16 angles
- [ ] **Run-time cache** (`src/cache.s`): sizes and angles made when needed, for sets too big to hold
- [ ] Experiment: true front-to-back drawing with a one-plane screen mask, measured against culling

## Not tested yet

- A real Kickstart, in WinUAE or on hardware. So far only FS-UAE with the AROS ROM, where an A500 with
  1MB and an A1200 both hold 50 frames a second and return to the Shell
- An A500 with 512K. AROS itself leaves too little memory there to try; the demo needs about 215K of chip memory
- Kickstart 1.x

## Known limits

- PAL only. Starts from the Shell or a boot disk, not from a Workbench icon
- Every image must share one 16-colour palette
- Overlapping images are cleared twice where they overlap

## Ideas

- Drop the extra word when an image happens to line up with a word: 1 position in 16
- Prescale or sort by blit width, so that sizes just over a multiple of 16 pixels are avoided
