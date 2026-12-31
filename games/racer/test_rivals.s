; test_rivals.s - rivals.s on its own at $10000, for test_rivals.py
	org	$10000
	bra.w	rivals_reset			; +0
	bra.w	rivals_update			; +4
	bra.w	rivals_touch			; +8
	dc.l	rivals,objects,rival_ladder,speed,bend,camera_x,crash,bump_time,bump_push	; +12
	dc.w	RIVALS,RIVAL,OBJECT,RIVAL_FRAME,Z_GONE,Z_FAR,HIT_Z,BIKE_LENGTH,BIKE_WIDTH	; +48
	dc.w	rv_x,rv_speed,rv_ahead,HARD_HIT,RIVAL_EDGE,LEFT_BEHIND,FAR_AHEAD		; +66
	include	"engine.i"
Z_GONE		equ	128
Z_FAR		equ	2048
HIT_Z		equ	186
SCENERY		equ	1
FLAGS		equ	1
RIVALS		equ	8
RIVAL_FRAME	equ	960
STEPS		equ	25
MISTY_STEP	equ	12
set_ladders	equ	8
MIST_RIVALS_2	equ	0
MIST_RIVALS_13	equ	0
MIST_RIVALS_14	equ	0
MIST_RIVALS_16	equ	0
MIST_RIVALS_17	equ	0
	include	"rivals.s"
crash_start:	move.w	#3,crash
	rts
speed:		dc.w	0
bend:		dc.w	0
tunnel_on:	dc.w	0
place:		dc.w	0
set_loaded:	dc.w	-1
set_area:	ds.l	4
stage:		dc.w	4
phase:		dc.w	2
PHASE_FINISHED	equ	4
camera_x:	dc.w	0
crash:		dc.w	0
rival_other:	ds.w	RIVALS
works_on:	dc.w	0
rocks_on:	dc.w	0
rock_z:		dc.w	0
rock_x:		dc.w	0
ROCK_WARNING	equ	1500
ROCK_OPEN	equ	50
works_z:	dc.l	0
WORKS_OPEN	equ	14
WORKS_WARNING	equ	2700
WORKS_LENGTH	equ	4140
objects:	ds.b	OBJECT*(SCENERY+FLAGS+RIVALS)
rival_ladder:
