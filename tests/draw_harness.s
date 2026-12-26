; draw_harness.s - the drawing routines on their own at $10000, for test_draw.py
	org	$10000
	include	"hardware.i"
	include	"scaler.i"
	bra.w	draw_image			; +0
	bra.w	clear_drawn			; +4
	dc.l	LADDER_ENTRY,PLANE_ROW,SCREEN_ROW,CLEAR_ENTRY	; +8: checked by the test
	dc.l	rock_ladder,tree_ladder,tower_ladder		; +24
	include	"draw.s"
	include	"tables.i"
	cnop	0,4
rock_gfx:	incbin	"rock.gfx"
tree_gfx:	incbin	"tree.gfx"
tower_gfx:	incbin	"tower.gfx"
