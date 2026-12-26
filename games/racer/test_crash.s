; test_crash.s - crash.s on its own at $10000, for test_crash.py
	org	$10000
	bra.w	crash_check			; +0
	bra.w	crash_update			; +4
	bra.w	crash_reset			; +8
	dc.l	crash,speed,camera_x,objects,player_image,player_y,overlays		; +12
	dc.l	rock_ladder,tree_ladder,tower_ladder,wreck_frames,puff_frames		; +40
	dc.w	LEANS*2+1,HIT_Z,RIDER_LINE,OBJECT,KERB_X,OBJECTS			; +60
	include	"engine.i"
LEANS	equ	4
OBJECTS	equ	16
	include	"crash.s"
speed:		dc.w	0
bend:		dc.w	0
camera_x:	dc.w	0
player_image:	dc.w	0
player_x:	dc.w	0
player_y:	dc.w	0
player_colours:	dc.l	0
player_palette:
objects:	ds.b	OBJECT*OBJECTS
overlays:	ds.b	OVERLAY*OVERLAYS
rock_ladder:	ds.b	LADDER_ENTRY
tree_ladder:	ds.b	LADDER_ENTRY
tower_ladder:	ds.b	LADDER_ENTRY
wreck_frames:	ds.b	LADDER_ENTRY*16
puff_frames:	ds.b	LADDER_ENTRY*5
