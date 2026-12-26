; shooter - an into-the-screen shooter in the style of Space Harrier. So far: a checkerboard to fly over
;
; Joystick in port 2: fly left, right, up and down. Fire: start.

OBJECTS		equ	16
SPEED		equ	20			; distance per 1/50 second
STAGE_BITS	equ	14				; a stage is 16384 long
STRAFE		equ	8			; sideways movement per 1/50 second
MAX_X		equ	320
CLIMB		equ	4			; up and down per 1/50 second
MAX_HEIGHT	equ	310				; the least is LOWEST_CAMERA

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
	clr.w	camera_z			; start from the beginning of the first stage
	movem.l	d0-d4,-(sp)
	bsr	hud_clear_middle
	bsr	reset_objects
	movem.l	(sp)+,d0-d4
.no_fire:
	muls	#STRAFE,d0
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
	asr.w	#2,d0				; the mountains are far away: they move a quarter as much as the ground
	move.w	d0,pan

	muls	#CLIMB,d1			; up is climbing
	muls	d4,d1
	move.w	camera_height,d0
	sub.w	d1,d0
	cmp.w	#MAX_HEIGHT,d0
	ble.s	.not_high
	move.w	#MAX_HEIGHT,d0
.not_high:
	cmp.w	#LOWEST_CAMERA,d0
	bge.s	.not_low
	move.w	#LOWEST_CAMERA,d0
.not_low:
	move.w	d0,camera_height
	sub.w	#LOWEST_CAMERA,d0		; and the horizon sinks, by a sixth as much
	mulu	#MAX_HORIZON-LOWEST_HORIZON,d0
	divu	#MAX_HEIGHT-LOWEST_CAMERA,d0
	add.w	#LOWEST_HORIZON,d0
	move.w	d0,horizon

	mulu	#SPEED,d4
	move.w	d4,distance
	add.w	d4,camera_z
	and.l	#$ffff,d4
	add.l	d4,score

; the stage depends on the distance only. Each has its own colours for the checks
	moveq	#0,d0
	move.w	camera_z,d0
	lsr.l	#8,d0
	lsr.l	#STAGE_BITS-8,d0
	divu	#STAGES,d0
	swap	d0				; the remainder
	move.w	d0,stage
	add.w	d0,d0
	add.w	d0,d0
	lea	checker_stages,a0
	move.l	(a0,d0.w),checker_floor+fl_colours
	rts

; the score, and the title until fire is pressed
; one part each time, as working out the digits takes a while
show_hud:
	addq.b	#1,hud_turn
	moveq	#3,d0
	and.b	hud_turn,d0
	beq	show_statistics
	subq.b	#1,d0
	beq.s	.score
	subq.b	#1,d0
	bne.s	.title
	lea	text_stage(pc),a0
	moveq	#0,d0
	moveq	#7,d1
	bsr	hud_print
	moveq	#1,d2
	add.w	stage,d2
	moveq	#1,d0
	moveq	#11,d1
	moveq	#1,d3
	bra	hud_number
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
text_stage:	dc.b	'STAGE',0
text_title:	dc.b	'  SHOOTER   ',0
		dc.b	' PRESS FIRE ',0
playing:	dc.b	0
hud_turn:	dc.b	0
	even
score:	dc.l	0
stage:	dc.w	0				; from 0

	section	tables,data
game_floor:	dc.l	checker_floor
; across, height above the ground, order from near to far, image
objects:
	OBJECT_AT	-250,0,0,tree
	OBJECT_AT	190,0,1,bush
	OBJECT_AT	-60,120,2,craft
	OBJECT_AT	330,0,3,tree
	OBJECT_AT	400,90,4,boulder
	OBJECT_AT	-150,0,5,bush
	OBJECT_AT	-480,0,6,rock
	OBJECT_AT	90,150,7,craft
	OBJECT_AT	-340,0,8,tree
	OBJECT_AT	120,0,9,rock
	OBJECT_AT	-200,70,10,boulder
	OBJECT_AT	260,0,11,bush
	OBJECT_AT	-420,0,12,bush
	OBJECT_AT	0,95,13,craft
	OBJECT_AT	-230,0,14,rock
	OBJECT_AT	400,0,15,tree
