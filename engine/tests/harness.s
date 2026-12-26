; harness.s - the drawing and floor routines on their own at $10000, for test_draw.py and test_floor.py
	org	$10000
	include	"hardware.i"
	include	"engine.i"
	bra.w	draw_image			; +0
	bra.w	clear_drawn			; +4
	dc.l	LADDER_ENTRY,PLANE_ROW,SCREEN_ROW,CLEAR_ENTRY	; +8: checked by the test
	dc.l	rock_ladder,tree_ladder,tower_ladder		; +24
	bra.w	floor_update			; +36
	dc.l	road_floor,checker_floor,FLOOR_COPPER	; +40
	include	"draw.s"
	include	"floor.s"
	include	"tables.i"
	include	"floor.i"
	cnop	0,4
	include	"tables_gfx.i"
	include	"floor_gfx.i"
