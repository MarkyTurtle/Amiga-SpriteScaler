; ceremony.s - the start, and everything after the finish
;
; The start: the bikes stand on the grid under a banner. Three red lights come on one by one, then all turn green.
; The finish: under another banner, between crowds, the bike goes on to the podium by itself. The rider gets off, somersaults onto the top step and is
; given the cup. Fireworks go off from the finish line on.
;
; The pictures are in the first and the last stage's sets: "extras" in make_stages.py. Everything is placed again every time, by how far there is to go to it. It uses
; the objects after the scenery, LINE_OBJECTS of them. They are also the banners at the checkpoints, and the signs before sharp bends, which are
; never near a line.

START_LINE	equ	345				; from where the bike stands to the banner
LIGHTS_FROM	equ	190				; the lights are seen until the banner is this near
LIGHT_TIME	equ	45				; for each
BEEP_PERIOD	equ	424
STOP_AT		equ	2700				; how far after the line the bike stops
PODIUM_AHEAD	equ	300				; where the podium is from there
PODIUM_LINE	equ	147				; the screen line of its top step
NEAR		equ	256				; a distance at which everything is drawn at full size
FIREWORKS	equ	3
BURST_TIME	equ	5				; for each of its five frames

; when what happens, in fiftieths after the bike has stopped
GETS_OFF	equ	35
JUMPS		equ	80
LANDS		equ	116
OFFICIAL_IN	equ	125				; the official comes in from the right
OFFICIAL_THERE	equ	175
GETS_CUP	equ	190
CUP_UP		equ	220
MAY_LEAVE	equ	300				; fire goes back to the title from here on
ALL_OVER	equ	1050
BESIDE_BIKE	equ	36
JUMP_HIGH	equ	46

; Changes nothing
ceremony_reset:
	move.l	#player_gfx,player_frames
	move.l	#player_shape,player_shapes
	clr.w	ceremony_time
	clr.w	start_time
	clr.w	finish_time
	clr.w	crowd_noise
	clr.l	music_at
	rts

winner_shapes:						; his four frames are whole
	rept	4
	dc.l	REPTN*PLAYER_FRAME
	dc.w	PLAYER_LINES,(PLAYER_LINES+1)*4
	endr

; --- the start

; waiting for the lights. in: d5.w = fiftieths, a6 = CUSTOM. Changes d0-d3/a0-a1
start_update:
	tst.w	set_loaded			; the disk may still be on its way back from the last stage
	bne	.done
	tst.w	picture_left
	bne	.done
	move.w	start_time,d0
	move.w	d0,d1
	add.w	d5,d1
	move.w	d1,start_time
	ext.l	d0
	divu	#LIGHT_TIME,d0
	ext.l	d1
	divu	#LIGHT_TIME,d1
	cmp.w	d0,d1
	beq	.done
	cmp.w	#4,d1
	blt	.red
	move.w	#PHASE_RACE,phase
	lea	fx_go,a0			; go
	bsr	fx_play
	moveq	#RACE_MUSIC,d0
	bra	play_music
.red:
	moveq	#0,d0
	move.w	#BEEP_PERIOD,d1
	moveq	#45,d2
	move.w	#700,d3
	bra	sound_play
.done:
	rts

; --- over the line

; what there is at the start, at a checkpoint and after the finish. in: d4.w = distance, which move_objects has still to take off, d5.w = fiftieths, a6 = CUSTOM
; Changes d0-d7/a0-a2
place_line:
	lea	objects+OBJECT*SCENERY,a0	; nothing at first
	move.w	#Z_FAR-1,d0
	add.w	d4,d0
	lea	hit_half+SCENERY*2,a1
	moveq	#LINE_OBJECTS-1,d1
.hide:
	move.w	#-1,(a1)+
	clr.l	ob_ladder(a0)
	clr.w	ob_y(a0)
	move.w	d0,ob_z(a0)
	lea	OBJECT(a0),a0
	dbra	d1,.hide
	lea	objects+OBJECT*SCENERY,a0

	move.w	phase,d0
	beq	place_signs
	tst.w	stage
	bne	.not_start
	move.l	#START_LINE,d6			; the start
	sub.l	travelled,d6
	cmp.l	#Z_GONE,d6
	blt	.not_start
	tst.w	set_loaded
	bne	.nothing
	move.l	#set_area+GANTRY_TEXT_0,d7
	add.l	set_area+set_ladders,d7
	lea	banner_parts(pc),a1
	bsr	banner
	bra	start_lights
.not_start:
	move.l	checkpoint,d6
	sub.l	travelled,d6			; d6 = how far to the line
	cmp.w	#PHASE_FINISHED,phase
	blt	.racing
	cmp.l	#Z_GONE,d6
	blt	place_ceremony
.racing:
	cmp.l	#Z_GONE,d6
	blt	place_signs
	cmp.l	#Z_FAR-4,d6
	bge	place_signs
	cmp.w	#PLACES,next_place		; does the race end there?
	bne	.checkpoint
	move.w	place,d0
	cmp.w	set_loaded,d0
	bne	.nothing
	moveq	#en_words,d0
	bsr	ending_part
	move.l	d0,d7
	lea	banner_parts(pc),a1
	bra	banner
.checkpoint:
	move.l	#gantry_check_ladder,d7
	lea	wide_banner_parts(pc),a1
	bra	banner
.nothing:
	rts

; a banner between two masts. in: d6.w = how far away, d4.w as above, a0 = objects, a1 = its parts, d7 = the LADDER_ENTRYs of the words. Changes d0-d3/a0-a1
banner:
	moveq	#LINE_OBJECTS-1,d3
.part:
	move.w	(a1)+,d0
	cmp.w	#NEAR,d6			; the pictures do not grow from there on, so do not move the parts of it apart
	bge	.spread
	cmp.w	#1,2(a1)
	bne	.spread
	muls	d6,d0
	asr.l	#8,d0				; (NEAR)
.spread:
	move.w	d0,ob_x(a0)
	move.w	(a1)+,d0
	cmp.w	#NEAR,d6			; the same goes for the two halves of a mast
	bge	.apart
	cmp.w	#2,(a1)
	bne	.apart
	muls	d6,d0
	asr.l	#8,d0
.apart:
	move.w	d0,ob_y(a0)
	move.w	(a1)+,d0
	add.w	d6,d0
	add.w	d4,d0
	move.w	d0,ob_z(a0)
	move.l	(a1)+,d0
	bne	.not_words
	move.l	d7,d0
.not_words:
	move.l	d0,ob_ladder(a0)
	lea	OBJECT(a0),a0
	dbra	d3,.part
	rts
; x, height, how much further away (1: the parts that fill the gap between others, 2: the upper halves of the masts), picture, or 0 for the words
PART	macro
	dc.w	\1,\2,\3
	dc.l	\4
	endm
MASTS	macro
	PART	-150,0,3,gantry_post_ladder
	PART	150,0,3,gantry_post_ladder
	PART	-150,76,2,gantry_post_ladder
	PART	150,76,2,gantry_post_ladder
	endm
banner_parts:
	MASTS
	PART	-120,128,1,gantry_tile_ladder
	PART	-72,128,1,gantry_tile_ladder
	PART	72,128,1,gantry_tile_ladder
	PART	120,128,1,gantry_tile_ladder
	PART	0,125,0,0
LINE_OBJECTS	equ	(*-banner_parts)/10
wide_banner_parts:
	MASTS
	PART	-121,128,1,gantry_tile_ladder
	PART	-85,128,1,gantry_tile_ladder
	PART	85,128,1,gantry_tile_ladder
	PART	121,128,1,gantry_tile_ladder
	PART	0,125,0,0

; signs before the sharper bends, on the outside: more of them for those that cannot be taken at full speed. They are worked out from the track, and
; stand still because it does. in: a0 = LINE_OBJECTS objects. at_section and along are from before this distance, so it is not added. Changes d0-d3/d5-d7/a0-a2
SIGN_BEND	equ	2800
SIGN_SPACE	equ	160
SIGN_LAST	equ	320				; how far into the bend
SIGN_X		equ	176
SIGN_HALF	equ	15				; of what can be hit
place_signs:
	lea	hit_half+SCENERY*2,a1
	move.l	at_section,a2
	moveq	#0,d6
	move.w	along,d6
	neg.l	d6				; d6 = how far to the start of the section
	moveq	#LINE_OBJECTS,d7		; d7 = objects left
	bsr	place_fork_sign
	bsr	place_drifts
	tst.w	d7
	ble	.done
	bsr	place_hazards
	bsr	place_over
	tst.w	d7
	ble	.done
	tst.b	works_on
	bne	place_works
.section:
	cmp.l	#Z_FAR+4*SIGN_SPACE,d6
	bge	.done
	tst.w	ts_length(a2)
	beq	.done
	move.w	ts_bend(a2),d0
	move.w	#-SIGN_X,d2
	move.l	#chevron_right_ladder,d3
	tst.w	d0
	bpl	.to_the_right
	neg.w	d0
	neg.w	d2
	move.l	#chevron_left_ladder,d3
.to_the_right:
	cmp.w	#SIGN_BEND,d0
	blt	.next_section
	moveq	#3-1,d5
	move.l	d6,d1				; the last stands where the road begins to turn
	add.l	#SIGN_LAST-2*SIGN_SPACE,d1
	cmp.w	#MAX_BEND,d0
	ble	.sign
	moveq	#5-1,d5
	sub.l	#2*SIGN_SPACE,d1
.sign:
	cmp.l	#Z_GONE,d1
	blt	.next_sign
	cmp.l	#Z_FAR,d1
	bge	.done
	tst.w	d7
	beq	.done
	move.l	d1,d0				; just beyond a tunnel?
	add.l	travelled,d0
	cmp.l	signs_from,d0
	blt	.next_sign
	subq.w	#1,d7
	move.w	d2,ob_x(a0)
	move.w	d1,ob_z(a0)
	move.l	d3,ob_ladder(a0)
	move.w	#SIGN_HALF,(a1)+
	lea	OBJECT(a0),a0
.next_sign:
	add.l	#SIGN_SPACE,d1
	dbra	d5,.sign
.next_section:
	moveq	#0,d0
	move.w	ts_length(a2),d0
	add.l	d0,d6
	lea	SECTION(a2),a2
	bra	.section
.done:
	rts

; under the banner. in: d6.w = how far away it is. Changes d0-d1/a1
start_lights:
	cmp.w	#LIGHTS_FROM,d6
	blt	.gone
	tst.w	crash
	bne	.gone
	moveq	#0,d0
	move.w	start_time,d0
	divu	#LIGHT_TIME,d0
	cmp.w	#4,d0
	ble	.which
	moveq	#4,d0
.which:
	lsl.w	#5,d0				; * LADDER_ENTRY
	ext.l	d0
	add.l	#set_area+LIGHTS_0,d0
	add.l	set_area+set_ladders,d0
	lea	overlays,a1
	move.l	d0,ov_entry(a1)
	move.w	#SCREEN_W/2,ov_x(a1)
	move.l	#(ROAD_HEIGHT-92)*256,d0
	divs	d6,d0
	add.w	#HORIZON,d0
	move.w	d0,ov_y(a1)
.gone:
	rts

; --- after the finish

; the bike goes to the middle of the road and stops at STOP_AT. out: d0.w and d1.w as from the joystick. Changes d2
finish_steer:
	move.l	checkpoint,d2
	add.l	#STOP_AT,d2
	sub.l	travelled,d2
	bgt	.go
	clr.w	speed
	moveq	#0,d0
	moveq	#0,d1
	rts
.go:
	divu	#48,d2				; d2 = how fast it should go: more slowly the nearer it is
	cmp.w	#3,d2
	bge	.not_last
	moveq	#3,d2
.not_last:
	moveq	#1,d1
	sub.w	speed,d2
	bmi	.speed_done			; (1 is slower)
	moveq	#0,d1
	tst.w	d2
	beq	.speed_done
	moveq	#-1,d1
.speed_done:
	moveq	#0,d0
	move.w	camera_x,d2
	cmp.w	#5,d2
	ble	.not_right
	moveq	#-1,d0
.not_right:
	cmp.w	#-5,d2
	bge	.not_left
	moveq	#1,d0
.not_left:
	rts

; in: d5.w = fiftieths, a6 = CUSTOM. out: d0.w = not 0 if it is time for the title. Changes d1-d3/a0-a1
finish_update:
	add.w	d5,finish_time
	move.w	finish_time,d0			; the crowd gets louder and softer
	lsr.w	#3,d0
	and.w	#15,d0
	btst	#3,d0
	beq	.louder
	eor.w	#15,d0
.louder:
	add.w	#14,d0
	cmp.w	#HIDDEN_PLACE,place
	blt	.crowd
	moveq	#0,d0				; there is nobody there
.crowd:
	move.w	d0,crowd_noise
	cmp.w	#PHASE_CEREMONY,phase
	beq	.ceremony
	tst.w	crash
	bne	.not_yet
	tst.w	speed
	bne	.not_yet
	move.l	checkpoint,d0
	add.l	#STOP_AT,d0
	cmp.l	travelled,d0
	bgt	.not_yet
	move.w	place,d0
	cmp.w	set_loaded,d0			; (a very slow disk)
	bne	.not_yet
	move.w	#PHASE_CEREMONY,phase
	clr.w	ceremony_time
.not_yet:
	moveq	#0,d0
	rts
.ceremony:
	move.w	camera_x,d0			; the last few steps to the middle
	beq	.in_middle
	bmi	.from_left
	subq.w	#2,d0
.from_left:
	addq.w	#1,d0
	move.w	d0,camera_x
	ext.l	d0
	lsl.l	#8,d0
	move.l	d0,across
.in_middle:
	move.w	ceremony_time,d0
	move.w	d0,d1
	add.w	d5,d1
	move.w	d1,ceremony_time
	cmp.w	#CUP_UP,d0
	bge	.music_on
	cmp.w	#CUP_UP,d1
	blt	.music_on
	move.l	#fanfare,music_at
	clr.w	tune_wait
.music_on:
	moveq	#0,d0
	cmp.w	#ALL_OVER,d1
	bge	.over
	cmp.w	#MAY_LEAVE,d1
	blt	.stay
	tst.b	fire
	beq	.stay
.over:
	moveq	#1,d0
.stay:
	rts

; the fireworks, the podium and the people on it. in: d4.w, d5.w, a6 as for place_line, d6.l = how far the line is behind. Changes d0-d7/a0-a2
place_ceremony:
	move.w	place,d0
	cmp.w	set_loaded,d0
	bne	.done
	move.w	d5,-(sp)
	lea	bursts(pc),a1
	moveq	#FIREWORKS-1,d7
.burst:
	move.w	bu_time(a1),d0
	add.w	(sp),d0
	bmi	.waits
	cmp.w	#BURST_TIME*5,d0
	blt	.burning
	bsr	random				; another one, somewhere else, in a while
	move.w	d0,d1
	and.w	#31,d1
	add.w	#12,d1
	neg.w	d1
	move.w	d1,bu_next(a1)
	bsr	random
	and.w	#255,d0
	sub.w	#128,d0
	move.w	d0,bu_x(a1)
	bsr	random
	move.w	d0,d1
	and.w	#31,d1
	add.w	#92,d1
	move.w	d1,bu_y(a1)
	move.w	bu_next(a1),d0
.waits:
	move.w	d0,bu_time(a1)
	bra	.next_burst
.burning:
	tst.w	bu_time(a1)
	bpl	.heard
	movem.l	d0/a0,-(sp)
	lea	fx_boom,a0
	bsr	fx_play
	movem.l	(sp)+,d0/a0
.heard:
	move.w	d0,bu_time(a1)
	ext.l	d0
	divu	#BURST_TIME,d0
	lsl.w	#5,d0				; * LADDER_ENTRY
	ext.l	d0
	move.l	d0,-(sp)
	moveq	#en_burst,d0
	bsr	ending_part
	add.l	(sp)+,d0
	move.l	d0,ob_ladder(a0)
	move.w	bu_x(a1),ob_x(a0)
	move.w	bu_y(a1),ob_y(a0)
	move.w	#NEAR+7,d0
	add.w	d4,d0
	move.w	d0,ob_z(a0)
.next_burst:
	lea	OBJECT(a0),a0
	lea	BURST(a1),a1
	dbra	d7,.burst
	addq.l	#2,sp

	cmp.w	#HIDDEN_PLACE,place
	bge	.no_podium
	add.l	#STOP_AT+PODIUM_AHEAD,d6
	cmp.l	#Z_FAR-4,d6
	bge	.done
	add.w	d4,d6
	clr.w	ob_x(a0)
	move.w	d6,ob_z(a0)
	move.l	#set_area+PODIUM_6,d0
	add.l	set_area+set_ladders,d0
	move.l	d0,ob_ladder(a0)
	lea	OBJECT(a0),a0
.no_podium:

	cmp.w	#PHASE_CEREMONY,phase
	bne	.done
	move.w	ceremony_time,d7		; d7 = time
	cmp.w	#GETS_OFF,d7
	bge	.off_the_bike
	move.w	#FOOT,player_image
	rts
.off_the_bike:
	move.w	#162,d0				; the bike stays where it is
	add.w	d4,d0
	move.w	d0,ob_z(a0)
	clr.w	ob_x(a0)
	moveq	#en_parked,d0
	bsr	ending_part
	move.l	d0,ob_ladder(a0)
	lea	OBJECT(a0),a0

	cmp.w	#JUMPS,d7
	bge	.jumping
	move.w	#STAND,player_image
	move.w	#SCREEN_W/2+BESIDE_BIKE,player_x
	move.w	#RIDER_LINE,player_y
	rts
.jumping:
	cmp.w	#HIDDEN_PLACE,place
	bge	hidden_ending
	cmp.w	#LANDS,d7
	bge	.landed
	move.w	d7,d0
	sub.w	#JUMPS,d0			; d0 = how far through the jump, of LANDS-JUMPS
	move.w	d0,d1
	muls	#-BESIDE_BIKE,d1
	divs	#LANDS-JUMPS,d1
	add.w	#SCREEN_W/2+BESIDE_BIKE,d1
	move.w	d1,player_x
	move.w	d0,d1
	muls	#PODIUM_LINE+4-RIDER_LINE,d1
	divs	#LANDS-JUMPS,d1
	add.w	#RIDER_LINE,d1
	moveq	#LANDS-JUMPS,d2			; and up and down again on the way
	sub.w	d0,d2
	mulu	d0,d2
	mulu	#JUMP_HIGH*4,d2
	divu	#(LANDS-JUMPS)*(LANDS-JUMPS),d2
	sub.w	d2,d1
	move.w	d1,player_y
	mulu	#8,d0
	divu	#LANDS-JUMPS,d0
	and.w	#7,d0
	add.w	#TUMBLE,d0
	move.w	d0,player_image
	rts
.landed:
	moveq	#0,d0				; without his helmet: 0 waiting, 1 with the cup,
	cmp.w	#GETS_CUP,d7
	blt	.rider
	moveq	#1,d0
	cmp.w	#CUP_UP,d7
	blt	.rider
	move.w	d7,d1				; 2 and 3 holding it up
	lsr.w	#4,d1
	and.w	#1,d1
	moveq	#2,d0
	add.w	d1,d0
.rider:
	move.w	d0,player_image
	add.w	d0,d0
	lea	player_anchors,a1
	move.w	(a1,d0.w),d1
	add.w	#SCREEN_W/2-24,d1
	move.w	d1,player_x
	move.w	#PODIUM_LINE+4,d1
	cmp.w	#6,d0				; hops, too
	bne	.on_his_feet
	subq.w	#3,d1
.on_his_feet:
	move.w	d1,player_y
	move.l	#set_area+WINNER_AT,player_colours
	move.l	#set_area+WINNER_AT+32,player_frames
	move.l	#winner_shapes,player_shapes

	move.w	d7,d0				; the official
	sub.w	#OFFICIAL_IN,d0
	blt	.done
	move.w	#OFFICIAL_THERE-OFFICIAL_IN,d1
	sub.w	d0,d1
	bpl	.coming
	moveq	#0,d1
.coming:
	mulu	#3,d1
	add.w	#62,d1
	move.w	d1,ob_x(a0)
	move.w	#5,ob_y(a0)
	move.w	#NEAR+2,d1
	add.w	d4,d1
	move.w	d1,ob_z(a0)
	moveq	#0,d0
	cmp.w	#GETS_CUP,d7
	blt	.with_cup
	move.w	d7,d0				; clapping
	lsr.w	#3,d0
	and.w	#1,d0
	addq.w	#1,d0
.with_cup:
	lsl.w	#5,d0				; * LADDER_ENTRY
	ext.l	d0
	add.l	#set_area+OFFICIAL_6,d0
	add.l	set_area+set_ladders,d0
	move.l	d0,ob_ladder(a0)
.done:
	rts

; where a picture is that all the finishes have, each in its own set. in: d0.w = en_words, en_parked or en_burst. out: d0.l = its LADDER_ENTRYs
ending_part:
	move.l	a1,-(sp)
	lea	endings(pc),a1
	cmp.w	#HIDDEN_PLACE,place
	blt	.known
	lea	ENDING(a1),a1
	beq	.known
	lea	ENDING(a1),a1
	cmp.w	#HIDDEN_PLACE+1,place
	beq	.known
	lea	ENDING(a1),a1
.known:
	move.l	(a1,d0.w),d0
	add.l	#set_area,d0
	add.l	set_area+set_ladders,d0
	move.l	(sp)+,a1
	rts
	rsreset
en_words	rs.l	1
en_parked	rs.l	1
en_burst	rs.l	1
ENDING		rs.b	0
endings:
	dc.l	GANTRY_TEXT_6,PARKED_6,BURST_6
	dc.l	GANTRY_TEXT_22,PARKED_22,BURST_22
	dc.l	GANTRY_TEXT_23,PARKED_23,BURST_23
	dc.l	GANTRY_TEXT_24,PARKED_24,BURST_24

	rsreset
bu_time		rs.w	1				; how long it has been burning; negative: until it goes off
bu_next		rs.w	1
bu_x		rs.w	1
bu_y		rs.w	1
BURST		rs.b	0
bursts:
	dc.w	-10,0,-70,105
	dc.w	-24,0,60,115
	dc.w	-41,0,5,100
start_time:	dc.w	0
finish_time:	dc.w	0
ceremony_time:	dc.w	0
