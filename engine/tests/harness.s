; harness.s - the drawing and floor routines on their own at $10000, for test_draw.py and test_floor.py
	org	$10000
	include	"hardware.i"
	include	"engine.i"
	include	"floor_copper.i"
	bra.w	draw_image			; +0
	bra.w	start_clear			; +4
	dc.l	LADDER_ENTRY,PLANE_ROW,SCREEN_ROW,CLEAR_ENTRY	; +8: checked by the test
	dc.l	rock_ladder,tree_ladder,tower_ladder		; +24
	bra.w	floor_update			; +36
	dc.l	road_floor,checker_floor,FLOOR_COPPER	; +40
	dc.l	hill_slope,brow_line,brow_z,clip_bottom		; +52
	dc.l	FLOOR_STATE_END,checker_stages			; +68
	bra.w	clear_step			; +76
	dc.l	clearing			; +80
	bra.w	draw_tiled			; +84
	dc.l	tiles_fine			; +88
	include	"draw.s"
	include	"backdrop.s"
	include	"floor.s"
	include	"checker.s"
	include	"tables.i"
	include	"floor.i"
bands_now:	ds.l	16
	cnop	0,4
	include	"tables_gfx.i"
	include	"floor_gfx.i"
