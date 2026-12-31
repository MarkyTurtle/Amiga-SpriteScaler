; crash.s - hitting the scenery: three degrees of it, by speed
;
;	CRASH_LOW	the bike stops dead and wobbles, and the rider puts a foot down
;	CRASH_MID	the bike goes down and slides away on its side. The rider slides after it, and gets up
;	CRASH_HIGH	the rider goes over the top, head over heels, and rolls on. The bike goes end over end
;
; Afterwards the bike goes back to the middle of the road, flashing for a moment, and standing still.
;
; What is seen when is in the scripts at the end. Movement is worked out for each fiftieth of a second, so a crash is the same at any
; frame rate. The rider is in the hardware sprites and stays in the middle of the screen; the bike, dust and shadow are overlays.
;
; test_crash.py runs these routines on an emulated 68000.

CRASH_LOW	equ	1
CRASH_MID	equ	2
CRASH_HIGH	equ	3
RECOVER		equ	4
WRECK_WORDS	equ	4				; the largest frame of wreck.png
WRECK_LINES	equ	64
MID_SPEED	equ	18				; the least speed for each. On grass the bike soon slows to less
HIGH_SPEED	equ	31

HIT_Z		equ	186				; how far away the front of the bike is
BIKE_BEND	equ	9				; the road's bend moves things at that distance by bend / 512
RIDER_LINE	equ	232				; the ground under the bike. The lower panel starts there: PANEL_LINE
MIDDLE		equ	0				; back to here after a crash,
RETURNS		equ	4				; this fast
GRAVITY		equ	4				; heights and speeds are in 1/16 of a pixel
WRECK_SLIDES	equ	32
FLASH_TIME	equ	50

; frames of player.png after the leans, as in make_player.py
KNOCK		equ	LEANS*2+1
KNOCKED		equ	KNOCK+1
FOOT		equ	KNOCK+2
SLIDE		equ	KNOCK+3				; two
LIE		equ	KNOCK+5
KNEEL		equ	KNOCK+6
STAND		equ	KNOCK+7
TUMBLE		equ	KNOCK+8				; eight
UPRIGHT		equ	LEANS
LEAN_IN		equ	-1				; leaning over towards the road,
LEAN_OUT	equ	-2				; or a little away from it
; frames of wreck.png
SPIN		equ	0				; eight, on its side
CARTWHEEL	equ	8				; eight
NOTHING		equ	-1
SHADOW		equ	4				; in puff.png

; has the bike hit something? If so, start the crash. in: d4.w = distance this time. Changes d0-d3/a0-a1
crash_check:
	lea	objects,a0
	lea	hit_half,a1
	moveq	#HITS-1,d2
	move.w	#HIT_Z,d5
	add.w	d4,d5
.object:
	cmp.w	ob_z(a0),d5			; does it get to the bike in this step?
	blt.s	.next
	cmp.w	#HIT_Z,ob_z(a0)
	ble.s	.next
	move.w	bend,d1
	moveq	#BIKE_BEND,d0
	asr.w	d0,d1
	add.w	ob_x(a0),d1
	sub.w	camera_x,d1			; d1 = how far to the right of the bike it is
	bpl.s	.right
	neg.w	d1
.right:
	move.w	(a1),d3
	cmp.w	d3,d1				; -1 if there is nothing
	ble.s	crash_start
	addq.w	#1,d3				; less than that: something with an opening, and the bike has to be inside
	bpl.s	.next
	neg.w	d3
	cmp.w	d3,d1
	bge.s	crash_start
.next:
	addq.l	#2,a1
	lea	OBJECT(a0),a0
	dbra	d2,.object
	cmp.l	#hit_half+HITS*2,a1		; and the extra ones
	bne.s	.none
	lea	objects+OBJECT*EXTRA_AT,a0
	move.w	extras_used,d2
	subq.w	#1,d2
	bpl.s	.object
.none:
	rts

; Changes d0/a0
crash_start:
	moveq	#1,d0				; which side of the road is it?
	tst.w	camera_x
	bpl.s	.side
	moveq	#-1,d0
.side:
	move.w	d0,crash_side
	clr.w	crash_time
	clr.w	rider_height
	clr.w	wreck_x
	clr.w	rider_rise
	clr.w	wreck_height
	clr.w	wreck_rise
	clr.w	puff_time
	clr.w	splash
	move.w	speed,d0
	cmp.w	#HIGH_SPEED,d0
	bge.s	.high
	cmp.w	#MID_SPEED,d0
	bge.s	.mid
	move.w	#CRASH_LOW,crash
	clr.w	speed
	move.w	#26,crash_slide
	lea	low_rider(pc),a0
	move.l	a0,rider_script
	lea	low_wreck(pc),a0
	bra.s	.scripts
.mid:
	move.w	#CRASH_MID,crash
	move.w	#45,crash_slide
	lea	mid_rider(pc),a0
	move.l	a0,rider_script
	lea	mid_wreck(pc),a0
	bra.s	.scripts
.high:
	move.w	#CRASH_HIGH,crash
	lsr.w	#2,d0				; the blow takes a quarter of the speed
	sub.w	d0,speed
	move.w	#84,rider_rise
	move.w	#60,wreck_rise
	move.w	#64,crash_slide
	lea	high_rider(pc),a0
	move.l	a0,rider_script
	lea	high_wreck(pc),a0
.scripts:
	move.l	a0,wreck_script
	rts

; forget it all. Changes nothing
crash_reset:
	clr.w	crash
	clr.l	overlays+ov_entry
	clr.l	overlays+OVERLAY+ov_entry
	rts

; go on with the crash, in place of steering. in: d5.w = fiftieths. out: d4.w = distance. Changes d0-d3/d5-d7/a0-a2
crash_update:
	moveq	#0,d4
	bra	.ticked
.tick:
	addq.w	#1,crash_time
	move.w	crash(pc),d0
	cmp.w	#RECOVER,d0
	beq	.recover

; slow down: by 1 every second time after a slide, every third after a flight
	move.w	speed,d1
	beq.s	.stopped
	move.w	d0,d2				; (2 or 3)
	moveq	#0,d3
	move.w	crash_time(pc),d3
	divu	d2,d3
	swap	d3
	tst.w	d3
	bne.s	.no_slower
	subq.w	#1,d1
	move.w	d1,speed
.no_slower:
	add.w	d1,d4
.stopped:
	move.w	crash_slide(pc),d0		; until then, the wreck slides away from the road, and the rider back towards it
	cmp.w	crash_time(pc),d0
	ble.s	.no_slide
	move.w	crash_side(pc),d0
	move.w	d0,d1
	muls	#WRECK_SLIDES,d1
	add.w	d1,wreck_x
	bsr	.to_middle
.no_slide:

; up and down. Both bounce, with less than half the speed each time
	lea	rider_height(pc),a0
	bsr	bounce
	lea	wreck_height(pc),a0
	bsr	bounce
	addq.w	#1,puff_time

	move.l	rider_script(pc),a0		; is it over?
.last:
	move.w	(a0),d0
	addq.l	#8,a0
	tst.w	(a0)
	bne.s	.last
	cmp.w	crash_time(pc),d0
	bgt.s	.ticked
	move.w	#RECOVER,crash
	clr.w	crash_time
	clr.w	speed
	bra.s	.ticked

; the bike is there again, standing still. It flashes, and goes to the road if it is not there yet
.recover:
	move.w	crash_side(pc),d0
	asl.w	#2,d0				; (RETURNS)
	bsr	.to_middle
	bne.s	.ticked
	cmp.w	#FLASH_TIME,crash_time
	blt.s	.ticked
	clr.w	crash
.ticked:
	dbra	d5,.tick

; what is seen
	clr.l	overlays+ov_entry
	clr.l	overlays+OVERLAY+ov_entry
	move.w	#SCREEN_W/2,player_x
	move.w	#RIDER_LINE,player_y
	move.l	#player_palette,player_colours
	move.w	crash(pc),d0
	beq	.upright
	cmp.w	#RECOVER,d0
	beq	.flashing

	move.l	rider_script(pc),a0
	bsr	script_frame
	cmp.w	#LEAN_IN,d0
	beq.s	.lean_in
	cmp.w	#LEAN_OUT,d0
	bne.s	.rider
	move.w	#UPRIGHT,d0
	add.w	crash_side(pc),d0
	bra.s	.rider
.lean_in:
	move.w	crash_side(pc),d0
	muls	#-LEANS,d0
	add.w	#UPRIGHT,d0
.rider:
	move.w	d0,player_image
	move.w	rider_height(pc),d0
	asr.w	#4,d0
	sub.w	d0,player_y

	move.l	wreck_script(pc),a0
	bsr	script_frame
	tst.w	d0
	bmi.s	.no_wreck
	lsl.w	#5,d0
	lea	wreck_frames,a0
	add.w	d0,a0
	bsr	wreck_ready
	lea	overlays+OVERLAY,a1
	move.l	a0,(a1)+
	move.w	wreck_x(pc),d0
	asr.w	#4,d0
	add.w	#SCREEN_W/2,d0
	move.w	d0,(a1)+
	move.w	wreck_height(pc),d0
	asr.w	#4,d0
	neg.w	d0
	add.w	#RIDER_LINE-6,d0		; a little further away than the rider
	move.w	d0,(a1)+
.no_wreck:
	bra	crash_dust
.flashing:
	moveq	#UPRIGHT,d0
	btst	#2,crash_time+1
	beq.s	.shown
	move.w	#SCREEN_H+100,player_y		; below the screen
.shown:
	move.w	d0,player_image
	rts
.upright:
	move.w	#UPRIGHT,player_image
	rts

; move by d0 towards the road, until MIDDLE. d0 has the sign of the side. out: Z set when there. Changes d0-d1
.to_middle:
	move.w	camera_x,d1
	sub.w	d0,d1
	tst.w	d0
	bmi.s	.from_left
	cmp.w	#MIDDLE,d1
	bge.s	.not_there
	move.w	#MIDDLE,d1
	cmp.w	camera_x,d1
	ble.s	.there
	bra.s	.stay
.from_left:
	cmp.w	#-MIDDLE,d1
	ble.s	.not_there
	move.w	#-MIDDLE,d1
	cmp.w	camera_x,d1
	bge.s	.there
.stay:
	moveq	#0,d0
	rts
.there:
	move.w	d1,camera_x
	moveq	#0,d0
	rts
.not_there:
	move.w	d1,camera_x
	moveq	#1,d0
	rts

; the wreck's pictures come without masks, so make the one that is needed: whatever is not colour 0. It is a frame of up to WRECK_WORDS by WRECK_LINES.
; in: a0 = LADDER_ENTRY. out: a0 = one that can be drawn. Changes d0-d3/a1-a2
wreck_ready:
	cmp.l	wreck_now(pc),a0
	beq.s	.same
	move.l	a0,wreck_now
	lea	wreck_entry,a1
	moveq	#LADDER_ENTRY/4-1,d0
.entry:
	move.l	(a0)+,(a1)+
	dbra	d0,.entry
	lea	wreck_entry,a1
	move.l	le_image(a1),a0
	lea	wreck_mask,a2
	move.l	a2,le_mask(a1)
	move.w	le_words(a1),d1
	move.w	le_height(a1),d3
	add.w	d1,d1				; bytes from one plane to the next
	movem.l	d4-d5/a3-a5,-(sp)
	lea	(a0,d1.w),a1			; a0, a1, a3 = the three planes,
	lea	(a1,d1.w),a3
	lea	(a2,d1.w),a4			; a2, a4, a5 = and those of the mask
	lea	(a4,d1.w),a5
	move.w	d1,d4
	lsr.w	#1,d4
	subq.w	#1,d4
	add.w	d1,d1				; past the other two planes
	bra.s	.next_line
.line:
	move.w	d4,d2
.word:
	move.w	(a0)+,d0
	or.w	(a1)+,d0
	or.w	(a3)+,d0
	move.w	d0,(a2)+
	move.w	d0,(a4)+
	move.w	d0,(a5)+
	dbra	d2,.word
	add.w	d1,a0
	add.w	d1,a1
	add.w	d1,a3
	add.w	d1,a2
	add.w	d1,a4
	add.w	d1,a5
.next_line:
	dbra	d3,.line
	movem.l	(sp)+,d4-d5/a3-a5
.same:
	lea	wreck_entry,a0
	rts

; the shadow while the rider is in the air, and a cloud of dust again and again while he slides. Changes d0-d1/a0-a1
crash_dust:
	lea	overlays,a1
	moveq	#SHADOW,d0
	move.w	rider_height(pc),d1
	cmp.w	#16*3,d1
	bgt.s	.show
	cmp.w	#CRASH_LOW,crash
	beq.s	.none
	tst.w	speed
	beq.s	.none
	moveq	#15,d0
	and.w	puff_time(pc),d0
	lsr.w	#2,d0
.show:
	lsl.w	#5,d0
	lea	puff_frames,a0
	add.w	d0,a0
	move.l	a0,(a1)+
	move.w	#SCREEN_W/2,d1
	cmp.l	#puff_frames+SHADOW*LADDER_ENTRY,a0
	beq.s	.under
	move.w	crash_side(pc),d0		; dust: beside him, or it would not be seen
	muls	#-22,d0
	add.w	d0,d1
.under:
	move.w	d1,(a1)+
	move.w	#RIDER_LINE+2,(a1)+
.none:
	rts

; a0 = a height, and then the speed it rises at. Changes d0-d1
bounce:
	move.w	(a0),d0
	move.w	2(a0),d1
	add.w	d1,d0
	subq.w	#GRAVITY,d1
	tst.w	d0
	bpl.s	.in_the_air
	moveq	#0,d0
	neg.w	d1
	mulu	#6,d1				; 3/8
	lsr.w	#4,d1
	cmp.w	#GRAVITY*2,d1
	bge.s	.in_the_air
	moveq	#0,d1
	clr.w	2(a0)
	clr.w	(a0)
	rts
.in_the_air:
	move.w	d0,(a0)
	move.w	d1,2(a0)
	rts

; the frame that a script has now. in: a0 = script. out: d0.w. Changes d1-d2/a0
script_frame:
	moveq	#0,d2				; d2 = when this part started
.part:
	move.w	(a0),d1
	beq.s	.after				; the end: what was there last
	cmp.w	crash_time(pc),d1
	bgt.s	.here
	move.w	d1,d2
	addq.l	#8,a0
	bra.s	.part
.after:
	subq.l	#8,a0
	move.w	2(a0),d0
	rts
.here:
	moveq	#0,d0
	move.w	crash_time(pc),d0
	sub.w	d2,d0
	divu	6(a0),d0
	and.l	#$ffff,d0
	divu	4(a0),d0
	swap	d0				; the remainder: which of the frames
	add.w	2(a0),d0
	rts

; lines of: until when, in fiftieths; first frame; how many frames, one after another and round again; how long for each
low_rider:
	dc.w	3,KNOCK,1,1
	dc.w	9,KNOCKED,1,1
	dc.w	13,KNOCK,1,1
	dc.w	20,LEAN_OUT,1,1
	dc.w	26,UPRIGHT,1,1
	dc.w	60,FOOT,1,1
	dc.w	0
low_wreck:
	dc.w	60,NOTHING,1,1
	dc.w	0
mid_rider:
	dc.w	5,LEAN_IN,1,1
	dc.w	52,SLIDE,2,5
	dc.w	70,LIE,1,1
	dc.w	88,KNEEL,1,1
	dc.w	115,STAND,1,1
	dc.w	0
mid_wreck:
	dc.w	5,NOTHING,1,1
	dc.w	45,SPIN,8,4
	dc.w	115,SPIN+1,1,1
	dc.w	0
high_rider:
	dc.w	64,TUMBLE,8,4
	dc.w	88,TUMBLE,8,6
	dc.w	118,LIE,1,1
	dc.w	138,KNEEL,1,1
	dc.w	165,STAND,1,1
	dc.w	0
high_wreck:
	dc.w	56,CARTWHEEL,8,3
	dc.w	80,SPIN,8,4
	dc.w	165,SPIN+5,1,1
	dc.w	0

wreck_now:	dc.l	0				; the entry that wreck_entry is made from
crash:		dc.w	0				; what kind, or 0
crash_time:	dc.w	0
crash_side:	dc.w	0				; 1: right of the road, -1: left
rider_script:	dc.l	0
wreck_script:	dc.l	0
rider_height:	dc.w	0
rider_rise:	dc.w	0
wreck_height:	dc.w	0
wreck_rise:	dc.w	0
wreck_x:	dc.w	0
puff_time:	dc.w	0
crash_slide:	dc.w	0				; for how long everything slides sideways
