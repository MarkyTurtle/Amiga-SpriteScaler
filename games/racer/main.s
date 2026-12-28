; racer - a driving game in the style of Pole Position and Hang-On. A race through six stages against the clock, with other bikes to pass
;
; Joystick in port 2: left and right lean, which steers when moving, up and down change speed: the brake light shows. Fire: start.

SCENERY		equ	13
RIVALS		equ	8				; the most at once: see rivals.s
FLAGS		equ	9				; banners, and signs before bends: LINE_OBJECTS in ceremony.s
HITS		equ	SCENERY+FLAGS			; what the bike can run into, if hit_half says so
OBJECTS		equ	SCENERY+FLAGS+RIVALS
NO_IMAGE_COUNT	equ	1
SPACES		equ	16				; places for scenery along the road, not all used
MAX_SPEED	equ	44			; distance per 1/50 second
STEER		equ	8			; sideways movement per 1/50 second, at full lean and full speed
MAX_X		equ	225				; onto the grass, as far as the nearest scenery
ROAD_EDGE	equ	145				; the outside of the kerb: ROAD_HALF + KERB in engine/tools/make_floor.py
GRASS_SPEED	equ	16				; on the grass the bike slows down to this, whatever the rider does,
GRASS_SLOWS	equ	3				; by 1 every so many fiftieths
LEANS		equ	4				; player.png has this many frames leaning each way
DRAG		equ	9				; how fast the sharpest bend at full speed pushes the bike outwards. More than STEER: brake!
MAX_BEND	equ	4800				; what DRAG is for. Some bends are sharper: see track.s
FULL_LEAN	equ	20				; the least speed for leaning right over
START_SPEED	equ	20				; of the camera, before there is a race

MUSIC		equ	1
WEATHER		equ	1				; weather.s
SECOND_ROAD	equ	1				; fork.s
EXTRA_CLEARS	equ	40				; tunnel.s, and the parts of what compose.s draws

	include	"engine.s"

; in: d0.w = fiftieths of a second since the last update, a6 = CUSTOM
; The car is moved one fiftieth at a time, so that it does the same at 25 updates a second as at 50
game_update:
	move.w	#ROAD_HEIGHT,camera_height
	move.w	d0,-(sp)
	move.w	d0,ticks
	bsr	show_hud
	bsr	read_joystick
	move.w	d1,stick
	move.b	fire_held,d3			; only when it has just been pressed
	move.b	d2,fire_held
	not.b	d3
	and.b	d3,d2
	move.b	d2,fire
	cmp.w	#PHASE_RACE,phase
	bge.s	.in_race
	moveq	#0,d0				; the title: nobody is driving. Nor before the lights are green
	moveq	#0,d1
.in_race:
	cmp.w	#PHASE_LATE,phase		; the race is over: slow down gently
	blt	.driving
	beq.s	.too_late
	bsr	finish_steer			; to the podium
	moveq	#0,d2
	bra.s	.driving
.too_late:
	moveq	#0,d1
	addq.w	#1,slowing
	cmp.w	#6,slowing
	blt.s	.driving
	clr.w	slowing
	moveq	#1,d1
.driving:
	tst.w	d1
	smi	throttle
	tst.b	d2
	beq.s	.no_fire
	tst.b	playing
	beq.s	.start
	movem.l	d0-d1,-(sp)
	bsr	hop
	movem.l	(sp)+,d0-d1
	bra.s	.no_fire
.start:
	st	playing
	tst.w	stick				; fire with the joystick held down: no time limit
	sgt	cheat
	movem.l	d0-d1,-(sp)
	bsr	hud_clear_middle
	bsr	start_race
	movem.l	(sp)+,d0-d1
.no_fire:
	tst.w	crash
	beq.s	.no_crash
	move.w	(sp)+,d5
	bsr	smoke_reset
	bsr	crash_update
	clr.w	lean
	move.w	camera_x,d0
	ext.l	d0
	lsl.l	#8,d0
	move.l	d0,across
	bra	.no_rider
.no_crash:
	move.w	d0,d6				; d6 = where the rider wants to lean
	muls	#LEANS*256,d6
	moveq	#0,d3				; the tyre turns, and the brake light shows, by changing colours
	btst	#5,camera_z+1
	beq.s	.no_roll
	addq.w	#4,d3
.no_roll:
	tst.w	d1
	ble.s	.no_brake
	addq.w	#8,d3
.no_brake:
	lea	rider_palettes(pc),a0
	move.l	(a0,d3.w),player_colours
	move.w	lean,d7
	move.l	across,d2
	move.w	speed,d3
	moveq	#0,d4				; d4 = distance
	move.w	(sp)+,d5
	bra	.moved
.move:
	cmp.w	#GRASS_SPEED,d3
	ble.s	.on_road
	cmp.w	#ROAD_EDGE,road_x
	bgt.s	.grass
	cmp.w	#-ROAD_EDGE,road_x
	bge.s	.on_road
.grass:
	subq.w	#1,grass_time			; the throttle is no help here
	bgt.s	.no_slower
	move.w	#GRASS_SLOWS,grass_time
	subq.w	#1,d3
.no_slower:
	tst.w	d1
	ble.s	.speed_done			; but the brake works
.on_road:
	tst.b	playing				; (the camera before a race just goes on)
	beq.s	.speed_done
	tst.w	d1
	ble.s	.no_brakes
	subq.w	#1,d3
	bpl.s	.speed_done
	moveq	#0,d3
	bra.s	.speed_done
.no_brakes:
	move.w	d3,d0				; in 1/256, so that it can change slowly
	lsl.w	#8,d0
	move.b	speed_part,d0
	move.w	d5,-(sp)
	moveq	#0,d5
	tst.w	d1
	beq.s	.rolling
	lea	gains(pc),a0
	move.b	(a0,d3.w),d5		; up: faster, but less and less so
	add.w	d5,d0
	cmp.w	#MAX_SPEED*256,d0
	bls.s	.new_speed
	move.w	#MAX_SPEED*256,d0
	bra.s	.new_speed
.rolling:
	lea	losses(pc),a0
	move.b	(a0,d3.w),d5		; neither: it rolls on, slower and slower
	sub.w	d5,d0
	bcc.s	.new_speed
	moveq	#0,d0
.new_speed:
	move.w	(sp)+,d5
	move.b	d0,speed_part
	lsr.w	#8,d0
	move.w	d0,d3
	bra.s	.speed_done
.speed_done:
	add.w	d3,d4

	moveq	#0,d0				; lean a little further towards d6
	lea	lean_rates(pc),a0
	move.b	(a0,d3.w),d0
	cmp.w	d6,d7
	beq.s	.leant
	blt.s	.lean_right
	sub.w	d0,d7
	cmp.w	d6,d7
	bge.s	.leant
	move.w	d6,d7
	bra.s	.leant
.lean_right:
	add.w	d0,d7
	cmp.w	d6,d7
	ble.s	.leant
	move.w	d6,d7
.leant:
	move.w	d3,d0				; but at low speed only so far, and upright when standing still
	mulu	#LEANS*256/FULL_LEAN,d0
	cmp.w	d0,d7
	ble.s	.not_too_right
	move.w	d0,d7
.not_too_right:
	neg.w	d0
	cmp.w	d0,d7
	bge.s	.not_too_left
	move.w	d0,d7
.not_too_left:

	move.w	d7,d0				; the lean and the speed together steer
	muls	d3,d0
	asr.l	#3,d0				; (so that it fits a word)
	muls	#STEER*256,d0
	divs	#LEANS*256*MAX_SPEED/8,d0
	ext.l	d0
	add.l	d0,d2
	tst.w	bump_time			; pushed by a rival
	beq.s	.no_push
	subq.w	#1,bump_time
	move.w	bump_push,d0
	ext.l	d0
	add.l	d0,d2
.no_push:
	tst.b	playing
	beq.s	.no_drag
	move.w	d3,d0				; and the bend pushes outwards, by its sharpness and the square of the speed
	mulu	d3,d0
	muls	bend,d0
	asr.l	#8,d0				; (so that it fits a word)
	asr.l	#1,d0
	muls	drag_now,d0
	divs	#MAX_SPEED*MAX_SPEED*MAX_BEND/512,d0
	ext.l	d0
	sub.l	d0,d2
.no_drag:
	add.l	side_wind,d2
	move.l	max_across,d0
	cmp.l	d0,d2
	ble.s	.not_right
	move.l	d0,d2
.not_right:
	neg.l	d0
	cmp.l	d0,d2
	bge.s	.moved
	move.l	d0,d2
.moved:
	dbra	d5,.move
	move.l	d2,across
	asr.l	#8,d2
	move.w	d2,camera_x
	move.w	d3,speed
	move.w	d7,lean
	bsr	smoke_update
	tst.b	playing
	beq.s	.no_rider
	add.w	#LEANS*256+128,d7		; the frame in the middle is upright
	lsr.w	#8,d7
	move.w	bump_time,d0			; wobbling?
	beq.s	.no_wobble
	lsr.w	#1,d0
	and.w	#6,d0
	add.w	.wobble(pc,d0.w),d7
	bpl.s	.not_below
	moveq	#0,d7
.not_below:
	cmp.w	#LEANS*2,d7
	ble.s	.no_wobble
	moveq	#LEANS*2,d7
	bra.s	.no_wobble
.wobble:	dc.w	0,2,0,-2
.no_wobble:
	move.w	d7,player_image
	move.w	#SCREEN_W/2,player_x
	move.w	#SCREEN_H-10,player_y
	move.w	road_x,d0			; the grass is bumpy
	bpl.s	.right_side
	neg.w	d0
.right_side:
	cmp.w	#ROAD_EDGE,d0
	ble.s	.no_bump
	btst	#5,camera_z+1
	beq.s	.no_bump
	subq.w	#1,player_y
.no_bump:
	bsr	crash_check
.no_rider:
	move.w	ticks,d5
	bsr	stages_update
	move.w	ticks,d5
	cmp.w	#PHASE_START,phase		; they wait for the lights, too
	bne.s	.they_go
	moveq	#0,d5
.they_go:
	bsr	rivals_update
	movem.l	d4,-(sp)
	bsr	fork_rivals
	movem.l	(sp)+,d4
	cmp.w	#PHASE_FINISHED,phase
	bge.s	.no_touch
	tst.b	playing
	beq.s	.no_touch
	bsr	rivals_touch
.no_touch:
	move.w	ticks,d5
	movem.w	d4,-(sp)
	bsr	sound_update
	movem.w	(sp)+,d4
	move.w	d4,distance
	add.w	d4,camera_z
	move.w	d4,d0
	bsr	track_advance
	move.w	turned_before,d0		; the backdrop turns at a fork, too
	add.w	fork_turned,d0
	add.w	split_turned,d0
	add.w	d0,pan
	move.w	split_bend,d0
	add.w	d0,bend
	rts

; for testing. In a race without a time limit, fire moves the bike on by a part of the stage, but not beyond where the next fork comes into view. Changes d0-d4/a0
HOP		equ	12000
hop:
	tst.b	cheat
	beq.s	.done
	cmp.w	#PHASE_RACE,phase
	bne.s	.done
	tst.w	crash
	bne.s	.done
	move.w	place,d0			; only when everything for this stage is there
	cmp.w	set_loaded,d0
	bne.s	.done
	tst.w	fade_step
	bne.s	.done
	move.l	checkpoint,d3
	sub.l	#QUIET+FORK_SEEN+200,d3
	sub.l	travelled,d3
	ble.s	.done
	cmp.l	#HOP,d3
	ble.s	.near
	move.l	#HOP,d3
.near:
	and.w	#$ff00,d3			; (so that the stripes stay where they are)
	add.l	d3,travelled
	add.w	d3,camera_z
	move.w	d3,d0
	bra	track_advance
.done:
	rts

; everything back to where it was when the program started, so that every race is the same. Changes d0/a0-a1
start_race:
	bsr	crash_reset
	bsr	smoke_reset
	bsr	sound_reset
	bsr	end_music			; silence, for the starting signal
	bsr	ceremony_reset
	clr.w	lean
	clr.w	grass_time
	sf	speed_part
	clr.w	camera_x
	clr.l	across
	clr.w	camera_z
	clr.w	speed
	moveq	#PHASE_START,d0
	bsr	stages_reset
	bsr	rivals_reset
	bra	track_reset

; for each speed, what the bike gains and what it loses by itself in a fiftieth, in 1/256
gains:
	dc.b	77,78,79,81,82,83,84,86,87,88,90,91,92,90,87
	dc.b	85,82,80,78,75,73,70,68,65,63,60,58,56,53,51
	dc.b	48,46,43,41,38,36,34,31,29,26,24,21,19,17,14
losses:
	dc.b	13,13,14,15,15,16,17,17,18,19,19,20,20,21,22
	dc.b	22,23,24,24,25,26,26,27,28,28,29,29,30,31,31
	dc.b	32,33,33,34,35,35,36,36,37,38,38,39,40,40,41
; and how fast the rider leans over, in 1/256 of a frame of animation: the wheels resist it at high speed
lean_rates:
	dc.b	0,5,10,15,20,25,30,35,40,45,50,55,60,65,70
	dc.b	75,80,85,90,95,100,99,98,98,97,96,95,94,93,92
	dc.b	92,91,90,89,88,88,87,86,85,84,83,82,82,81,80
	even
ticks:	dc.w	0				; fiftieths since the last update
speed:	dc.w	START_SPEED
lean:	dc.w	0
grass_time:	dc.w	0
slowing:	dc.w	0
speed_part:	dc.b	0				; of speed, in 1/256
fire:		dc.b	0				; has fire been pressed since the last update?
fire_held:	dc.b	0
cheat:		dc.b	0				; no time limit: see hop
throttle:	dc.b	0				; is it open?
skids:		dc.b	0				; the back tyre: see smoke.s
	even
stick:		dc.w	0				; -1: up, 1: down
across:	dc.l	0				; camera_x, in 1/256
max_across:	dc.l	MAX_X*256			; how far it can go to each side
side_wind:	dc.l	0				; added to it every fiftieth
rider_palettes:	dc.l	player_palette,player_palette_roll,player_palette_brake,player_palette_brake_roll

	section	sets,bss
wreck_entry:	ds.b	LADDER_ENTRY				; crash.s
	section	copper,bss_c
wreck_mask:	ds.w	WRECK_WORDS*WRECK_LINES*PLANES
	section	program,code
	include	"track.s"
	include	"crash.s"
	include	"smoke.s"
	include	"rivals.s"
	include	"stages.i"
	include	"stages.s"
	include	"fork.s"
	include	"weather.s"
	include	"works.s"
	include	"tunnel.s"
	include	"storm.s"
	include	"fog.s"
	include	"over.s"
	include	"ceremony.s"
	include	"sound.s"

; the time, the speed, and the title until fire is pressed
; one part each time, as working out the digits takes a while
show_hud:
	addq.b	#1,hud_turn
	moveq	#3,d0
	and.b	hud_turn,d0
	bne.s	.not_statistics
	tst.b	names_shown			; before a fork: where the left road goes
	beq	show_statistics
	move.l	name_left,a0
	moveq	#2,d0
	moveq	#0,d1
	bra	hud_print
.not_statistics:
	subq.b	#1,d0
	beq.s	.time
	subq.b	#1,d0
	beq.s	.speed
	bra	.title
.time:
	lea	text_time(pc),a0
	tst.b	cheat
	beq.s	.limit
	lea	text_free(pc),a0
.limit:
	moveq	#0,d0
	moveq	#0,d1
	bsr	hud_print
	tst.b	names_shown			; and the right one
	beq.s	.stage
	move.l	name_right,a0
	moveq	#2,d0
	moveq	#6,d1
	bsr	hud_print
	bra.s	.seconds
.stage:
	lea	text_stage(pc),a0
	moveq	#2,d0
	moveq	#6,d1
	bsr	hud_print
	moveq	#0,d2
	move.w	stage,d2
	addq.w	#1,d2
	moveq	#2,d0
	moveq	#11,d1
	moveq	#1,d3
	bsr	hud_number
.seconds:
	moveq	#0,d2
	move.w	time_left,d2
	add.w	#49,d2
	divu	#50,d2
	ext.l	d2
	moveq	#1,d0
	moveq	#0,d1
	moveq	#3,d3
	bra	hud_number
.speed:
	lea	text_speed(pc),a0
	moveq	#0,d0
	moveq	#7,d1
	bsr	hud_print
	move.w	speed,d2
	mulu	#7,d2
	moveq	#1,d0
	moveq	#9,d1
	moveq	#3,d3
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
	move.w	result,d0			; how the last race ended
	beq.s	.playing
	cmp.w	#PHASE_FINISHED,d0
	bge.s	.finished
	lea	text_reached(pc),a0
	moveq	#7,d0
	moveq	#0,d1
	bsr	hud_print
	moveq	#0,d2
	move.w	result_stage,d2
	addq.w	#1,d2
	moveq	#7,d0
	moveq	#9,d1
	moveq	#1,d3
	bra	hud_number
.finished:
	lea	text_finished(pc),a0
	moveq	#7,d0
	moveq	#0,d1
	bsr	hud_print
	move.l	result_time,d2
	divu	#50,d2
	ext.l	d2
	moveq	#7,d0
	moveq	#8,d1
	moveq	#3,d3
	bra	hud_number
.playing:
	rts

text_time:	dc.b	'TIME',0
text_free:	dc.b	'FREE',0
text_stage:	dc.b	'STAGE',0
text_reached:	dc.b	'   STAGE    ',0
text_finished:	dc.b	' TIME       ',0
text_speed:	dc.b	'SPEED',0
text_title:	dc.b	'   RACER    ',0
		dc.b	' PRESS FIRE ',0
playing:	dc.b	0
hud_turn:	dc.b	0
	even

	section	tables,data
game_floor:	dc.l	road_floor
objects:
	rept	SCENERY				; stages.s puts something there. The places are SPACES apart
	dc.w	0,0,Z_GONE+(Z_FAR-Z_GONE)*REPTN/SPACES
	dc.l	0
	endr
	rept	FLAGS+RIVALS			; stages.s and rivals.s
	dc.w	0,0,Z_FAR-1
	dc.l	0
	endr
