; shooter - an into-the-screen shooter in the style of Space Harrier. So far: a checkerboard to fly over
;
; Joystick in port 2: fly left, right, up and down. Fire: start.

OBJECTS		equ	16
SPEED		equ	20			; distance per 1/50 second
STAGE_BITS	equ	14				; a stage is 16384 long
STRAFE		equ	12			; sideways movement per 1/50 second
MAX_X		equ	320
CLIMB		equ	4			; up and down the screen per 1/50 second
MAX_HEIGHT	equ	150				; the camera's, when the pilot is at the top. It rises much less than he does
TOP_HORIZON	equ	104				; where the horizon is from there. LOWEST_HORIZON on the ground
LOWEST_CAMERA	equ	64
GROUND_HEIGHT	equ	128				; near the ground the checks are smaller, as if seen from this high

BANK		equ	3				; player.png has this many frames banking each way,
RUN		equ	8				; then this many of running
VIEWS		equ	5				; and all of those for each of these places across the screen, from the left
VIEW_FRAMES	equ	BANK*2+1+RUN
RUN_STEP	equ	48				; distance for each of those
BANK_STEP	equ	144				; how fast, in 1/256 of a frame of animation
PILOT_X		equ	110				; how far across the screen the pilot goes, each way
PILOT_GROUND	equ	238				; the line under the pilot's feet, on the ground
PILOT_HIGH	equ	108				; and at the top
PILOT_CLIMB	equ	PILOT_GROUND-PILOT_HIGH
SHADOWS		equ	6				; sizes of his shadow
SHADOW_LINE	equ	PILOT_GROUND+5			; its lower edge, when he is on the ground
SHADOW_DROP	equ	8				; and how much further down it goes as he climbs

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
	move.w	d0,d6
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
	move.w	pilot_height,d0
	sub.w	d1,d0
	cmp.w	#PILOT_CLIMB,d0
	ble.s	.not_high
	move.w	#PILOT_CLIMB,d0
.not_high:
	tst.w	d0
	bpl.s	.not_low
	moveq	#0,d0
.not_low:
	move.w	d0,pilot_height
	move.w	d0,d1				; the camera follows some of the way
	mulu	#MAX_HEIGHT-LOWEST_CAMERA,d1
	divu	#PILOT_CLIMB,d1
	add.w	#LOWEST_CAMERA,d1
	move.w	d1,camera_height
	mulu	#TOP_HORIZON-LOWEST_HORIZON,d0	; and the horizon sinks a little
	divu	#PILOT_CLIMB,d0
	add.w	#LOWEST_HORIZON,d0
	move.w	d0,horizon
	bsr	move_pilot

	mulu	#SPEED,d4
	move.w	d4,distance
	add.w	d4,camera_z
	and.l	#$ffff,d4
	add.l	d4,score
	bsr	scale_ground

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

; From close to the ground, checks of one size would be huge at the front of the screen. So the floor is drawn as if from higher up, and
; everything about it is multiplied by the same amount, which leaves it moving at the speed of the things that stand on it.
; At LOWEST_CAMERA the checks are half size; at MAX_HEIGHT full size. The change is too gradual to see.
; Changes d0-d3/a0
scale_ground:
	lea	ground(pc),a0
	move.l	#ground,floor_view
	move.w	horizon,vw_horizon(a0)
	move.w	pan,vw_pan(a0)
	move.w	camera_height,d1		; d1 = real height
	move.w	d1,d2
	sub.w	#LOWEST_CAMERA,d2
	mulu	#MAX_HEIGHT-GROUND_HEIGHT,d2
	divu	#MAX_HEIGHT-LOWEST_CAMERA,d2
	add.w	#GROUND_HEIGHT,d2		; d2 = the floor's
	move.w	d2,vw_height(a0)
	move.w	camera_x,d0
	muls	d2,d0
	divs	d1,d0
	move.w	d0,vw_x(a0)
	move.w	distance,d0
	mulu	d2,d0
	lsl.l	#6,d0
	divu	d1,d0
	moveq	#0,d3				; the distance is added up, as the scale changes on the way. In 1/64
	move.w	d0,d3
	add.l	ground_z(pc),d3
	move.l	d3,ground_z-ground(a0)
	lsr.l	#6,d3
	move.w	d3,vw_z(a0)
	rts
ground:		ds.b	VIEW
ground_z:	dc.l	0
	even

; the pilot moves about the screen while the camera follows some of the way, and runs when it is as low as it goes.
; in: d4.w = fiftieths, d6.w = -1 left, 1 right. Changes d0-d1/d6
move_pilot:
	muls	#BANK*256,d6			; bank towards that way
	move.w	bank,d0
	move.w	d4,d1
	mulu	#BANK_STEP,d1
	cmp.w	d6,d0
	beq.s	.banked
	bgt.s	.left
	add.w	d1,d0
	cmp.w	d6,d0
	ble.s	.banked
	bra.s	.enough
.left:
	sub.w	d1,d0
	cmp.w	d6,d0
	bge.s	.banked
.enough:
	move.w	d6,d0
.banked:
	move.w	d0,bank
	tst.b	playing
	beq.s	.done

	move.w	camera_x,d1
	muls	#PILOT_X,d1
	divs	#MAX_X,d1
	add.w	#SCREEN_W/2,d1
	move.w	d1,player_x
	lea	overlays,a0			; his shadow is always on the screen, so that his height can be judged: smaller as he climbs
	move.w	pilot_height,d1
	mulu	#SHADOWS,d1
	divu	#PILOT_CLIMB+1,d1
	ext.l	d1
	lsl.w	#5,d1				; * LADDER_ENTRY
	add.l	#shadow_frames,d1
	move.l	d1,(a0)+
	move.w	player_x,(a0)+
	move.w	pilot_height,d1
	mulu	#SHADOW_DROP,d1
	divu	#PILOT_CLIMB,d1
	add.w	#SHADOW_LINE,d1
	move.w	d1,(a0)
	move.w	pilot_height,d1
	beq.s	.running
	neg.w	d1
	add.w	#PILOT_GROUND,d1
	move.w	d1,player_y
	lea	player_palette,a0		; the jets flicker
	btst	#6,camera_z+1
	beq.s	.flame
	lea	player_palette_flicker,a0
.flame:
	move.l	a0,player_colours
	add.w	#BANK*256+128,d0		; the frame in the middle is level
	lsr.w	#8,d0
	bra.s	pilot_view
.done:
	rts
.running:
	move.w	#PILOT_GROUND,player_y
	move.w	stride,d0			; how far into a stride: two steps
	add.w	distance,d0
	cmp.w	#RUN*RUN_STEP,d0
	bcs.s	.same_stride
	sub.w	#RUN*RUN_STEP,d0
.same_stride:
	move.w	d0,stride
	ext.l	d0
	divu	#RUN_STEP,d0
	add.w	#BANK*2+1,d0
; the pilot heads for the vanishing point, so he is seen from another side as he crosses the screen.
; in: d0.w = frame, without that. Changes d0-d1
pilot_view:
	move.w	camera_x,d1
	add.w	#MAX_X,d1
	mulu	#VIEWS,d1
	divu	#MAX_X*2+1,d1
	mulu	#VIEW_FRAMES,d1
	add.w	d1,d0
	move.w	d0,player_image
	rts

pilot_height:	dc.w	PILOT_CLIMB/2		; screen lines above PILOT_GROUND
bank:	dc.w	0
stride:	dc.w	0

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
	moveq	#3,d0
	moveq	#0,d1
	bsr	hud_print
	moveq	#5,d0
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
