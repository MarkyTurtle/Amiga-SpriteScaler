; racer - a driving game in the style of Pole Position and Hang-On. So far: a bending, hilly road to steer along
;
; Joystick in port 2: left and right steer, up and down change speed. Fire: start.

OBJECTS		equ	16
MAX_SPEED	equ	32			; distance per 1/50 second
STEER		equ	5			; sideways movement per 1/50 second
MAX_X		equ	320
START_SPEED	equ	16

	include	"engine.s"

; in: d0.w = fiftieths of a second since the last update, a6 = CUSTOM
; The car is moved one fiftieth at a time, so that it does the same at 25 updates a second as at 50
game_update:
	move.w	d0,-(sp)
	bsr	show_hud
	bsr	read_joystick
	tst.b	d2
	beq.s	.no_fire
	tst.b	playing
	bne.s	.no_fire
	st	playing
	movem.l	d0-d1,-(sp)
	bsr	hud_clear_middle
	bsr	start_race
	movem.l	(sp)+,d0-d1
.no_fire:
	muls	#STEER,d0
	move.w	camera_x,d2
	move.w	speed,d3
	moveq	#0,d4				; d4 = distance
	move.w	(sp)+,d5
	bra.s	.moved
.move:
	add.w	d0,d2				; steering
	cmp.w	#MAX_X,d2
	ble.s	.not_right
	move.w	#MAX_X,d2
.not_right:
	cmp.w	#-MAX_X,d2
	bge.s	.not_left
	move.w	#-MAX_X,d2
.not_left:
	sub.w	d1,d3				; up is faster
	bpl.s	.not_stopped
	moveq	#0,d3
.not_stopped:
	cmp.w	#MAX_SPEED,d3
	ble.s	.not_flat_out
	moveq	#MAX_SPEED,d3
.not_flat_out:
	add.w	d3,d4
.moved:
	dbra	d5,.move
	move.w	d2,camera_x
	move.w	d3,speed
	move.w	d4,distance
	add.w	d4,camera_z
	add.l	d4,score
	move.w	d4,d0
	bra	track_advance

; everything back to where it was when the program started, so that every race is the same. Changes d0/a0-a1
start_race:
	clr.w	camera_x
	clr.w	camera_z
	clr.l	score
	move.w	#START_SPEED,speed
	bsr	reset_objects
	bra	track_reset

speed:	dc.w	START_SPEED

	include	"track.s"

; the score, the speed, and the title until fire is pressed
; one part each time, as working out the digits takes a while
show_hud:
	addq.b	#1,hud_turn
	moveq	#3,d0
	and.b	hud_turn,d0
	beq	show_statistics
	subq.b	#1,d0
	beq.s	.score
	subq.b	#1,d0
	beq.s	.speed
	bra.s	.title
.score:
	lea	text_score(pc),a0
	moveq	#0,d0
	moveq	#0,d1
	bsr	hud_print
	move.l	score,d2
	lsr.l	#4,d2
	moveq	#1,d0
	moveq	#0,d1
	moveq	#6,d3
	bra	hud_number
.speed:
	lea	text_speed(pc),a0
	moveq	#0,d0
	moveq	#7,d1
	bsr	hud_print
	move.w	speed,d2
	mulu	#6,d2
	moveq	#1,d0
	moveq	#9,d1
	moveq	#3,d3
	bra	hud_number
.title:
	tst.b	playing
	bne.s	.playing
	lea	text_title(pc),a0
	moveq	#2,d0
	moveq	#0,d1
	bsr	hud_print
	moveq	#4,d0
	moveq	#0,d1
	bsr	hud_print
.playing:
	rts

text_score:	dc.b	'SCORE',0
text_speed:	dc.b	'SPEED',0
text_title:	dc.b	'   RACER    ',0
		dc.b	' PRESS FIRE ',0
playing:	dc.b	0
hud_turn:	dc.b	0
	even
score:	dc.l	0

	section	tables,data
game_floor:	dc.l	road_floor
; beside the road, which is 190 wide each side
objects:
	OBJECT_AT	-250,0,0,rock
	OBJECT_AT	300,0,1,tree
	OBJECT_AT	-420,0,2,tree
	OBJECT_AT	250,0,3,tower
	OBJECT_AT	700,0,4,rock
	OBJECT_AT	-260,0,5,tree
	OBJECT_AT	-800,0,6,tower
	OBJECT_AT	260,0,7,rock
	OBJECT_AT	-240,0,8,tower
	OBJECT_AT	520,0,9,tree
	OBJECT_AT	-600,0,10,rock
	OBJECT_AT	250,0,11,tree
	OBJECT_AT	-330,0,12,rock
	OBJECT_AT	900,0,13,tower
	OBJECT_AT	-250,0,14,tree
	OBJECT_AT	380,0,15,rock
