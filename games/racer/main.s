; racer - a driving game in the style of Pole Position and Hang-On. So far: a bending, hilly road to steer along
;
; Joystick in port 2: left and right steer, up and down change speed. Fire: start. Left mouse button: leave.

OBJECTS		equ	16
MAX_SPEED	equ	32			; distance per 1/50 second
STEER		equ	5			; sideways movement per 1/50 second
MAX_X		equ	320
BEND_STEP	equ	40			; how fast the road changes direction. The most is 4800
HILL_STEP	equ	5			; how fast the road rises and falls

	include	"engine.s"

; in: d0.w = fiftieths of a second since the last update, a6 = CUSTOM
game_update:
	move.w	d0,-(sp)
	bsr	show_hud
	bsr	read_joystick
	move.w	(sp)+,d4
	tst.b	d2
	beq.s	.no_fire
	tst.b	playing
	bne.s	.no_fire
	st	playing
	clr.l	score
	movem.l	d0-d4,-(sp)
	bsr	hud_clear_middle
	movem.l	(sp)+,d0-d4
.no_fire:

	muls	#STEER,d0
	muls	d4,d0
	add.w	camera_x,d0
	cmp.w	#MAX_X,d0
	ble.s	.not_right
	move.w	#MAX_X,d0
.not_right:
	cmp.w	#-MAX_X,d0
	bge.s	.not_left
	move.w	#-MAX_X,d0
.not_left:
	move.w	d0,camera_x

	move.w	speed,d0
	sub.w	d1,d0
	bpl.s	.not_stopped
	moveq	#0,d0
.not_stopped:
	cmp.w	#MAX_SPEED,d0
	ble.s	.not_flat_out
	moveq	#MAX_SPEED,d0
.not_flat_out:
	move.w	d0,speed
	mulu	d4,d0
	move.w	d0,distance
	add.w	d0,camera_z
	and.l	#$ffff,d0
	add.l	d0,score

; a new bend every 4096 of distance, reached gradually
	move.w	camera_z,d0
	lsr.w	#8,d0
	lsr.w	#4,d0
	add.w	d0,d0
	lea	bends(pc),a0
	move.w	(a0,d0.w),d0
	move.w	d4,-(sp)
	mulu	#BEND_STEP,d4			; d4 = most it can change now
	move.w	bend,d1
	sub.w	d1,d0				; d0 = still to go
	cmp.w	d4,d0
	ble.s	.not_far_right
	move.w	d4,d0
.not_far_right:
	neg.w	d4
	cmp.w	d4,d0
	bge.s	.not_far_left
	move.w	d4,d0
.not_far_left:
	add.w	d0,d1
	move.w	d1,bend

; hills, the same way
	move.w	camera_z,d0
	lsr.w	#8,d0
	lsr.w	#4,d0
	add.w	d0,d0
	lea	hills(pc),a0
	move.w	(a0,d0.w),d0
	move.w	(sp)+,d4
	mulu	#HILL_STEP,d4
	move.w	hill,d1
	sub.w	d1,d0
	cmp.w	d4,d0
	ble.s	.not_far_down
	move.w	d4,d0
.not_far_down:
	neg.w	d4
	cmp.w	d4,d0
	bge.s	.not_far_up
	move.w	d4,d0
.not_far_up:
	add.w	d0,d1
	move.w	d1,hill
	rts

speed:	dc.w	16
bends:	dc.w	0,2400,0,-3200,-3200,0,1600,4800,0,0,-4800,2400,0,3200,-1600,0
; positive: over a brow. negative: climbing
hills:	dc.w	0,0,400,-160,500,-200,-200,0,300,592,-200,0,-120,350,-200,200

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
