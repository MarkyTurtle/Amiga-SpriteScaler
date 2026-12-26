; cull.s - skipping images that are completely hidden.          PLACEHOLDER: nothing is ever hidden yet
;
; Plan (engine/DESIGN.md, "Hidden images"): a grid of 16 x 16 pixel cells, 20 across, so one longword per band of
; 16 lines. A first pass goes near to far on the CPU; each image is tested against the grid, then marks the cells
; that lie wholly inside its solid rectangle (le_solid_x...). Only what survives is drawn, far to near.

; in:	d0.w = x, d1.w = y, a0 = ladder entry, as for draw_image
; out:	Z set = draw it, Z clear = hidden. Changes nothing else
cull_test:
	cmp.w	d0,d0				; always Z
	rts
