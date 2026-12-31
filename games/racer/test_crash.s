; test_crash.s - crash.s on its own at $10000, for test_crash.py
	org	$10000
	bra.w	crash_check			; +0
	bra.w	crash_update			; +4
	bra.w	crash_reset			; +8
	dc.l	crash,speed,camera_x,objects,player_image,player_y,overlays		; +12
	dc.l	hit_half,0,0,wreck_frames,puff_frames		; +40
	dc.w	LEANS*2+1,HIT_Z,RIDER_LINE,OBJECT,MIDDLE,SCENERY			; +60
	dc.l	wreck_entry,wreck_now					; +72
	include	"engine.i"
LEANS	equ	4
SCENERY	equ	16
HITS	equ	SCENERY
EXTRAS	equ	1				; (not in use here)
EXTRA_AT	equ	SCENERY
	include	"crash.s"
speed:		dc.w	0
splash:		dc.w	0
extras_used:	dc.w	0
bend:		dc.w	0
camera_x:	dc.w	0
player_image:	dc.w	0
player_x:	dc.w	0
player_y:	dc.w	0
player_colours:	dc.l	0
player_palette:
objects:	ds.b	OBJECT*(SCENERY+EXTRAS)
overlays:	ds.b	OVERLAY*OVERLAYS
hit_half:	ds.w	SCENERY+EXTRAS
wreck_frames:	ds.b	LADDER_ENTRY*16
wreck_entry:	ds.b	LADDER_ENTRY
wreck_mask:	ds.w	WRECK_WORDS*WRECK_LINES*PLANES
puff_frames:	ds.b	LADDER_ENTRY*5
