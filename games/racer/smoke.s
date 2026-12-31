; smoke.s - smoke from the back tyre, when the bike goes round a sharp bend fast and leaning hard into it, and spray in the rain and from puddles
;
; There are up to two puffs at a time, one starting when the other is half way. Each drifts to the outside of the bend, growing
; and thinning out. They are the first two overlays, which a crash uses for other things: it puts an end to the smoke.

SMOKE_BEND	equ	1900				; it takes at least this bend,
SMOKE_SPEED	equ	30				; this speed
SMOKE_LEAN	equ	LEANS*256*3/4			; and this lean into the bend
SPRAY_SPEED	equ	34				; in the rain, from this speed on
SMOKE_FRAME	equ	4				; there are four of them in puff.png, each for so many fiftieths
SMOKE_TIME	equ	SMOKE_FRAME*4
TYRE		equ	5				; from the middle of the bike to where the smoke starts

	rsreset
sm_age		rs.w	1				; SMOKE_TIME or more: there is none
sm_side		rs.w	1				; 1: drifts to the right, -1: to the left
PUFF		rs.b	0

; Changes nothing
smoke_reset:
	move.w	#SMOKE_TIME,smoke+sm_age
	move.w	#SMOKE_TIME,smoke+PUFF+sm_age
	clr.w	smoke_wait
	rts

; once an update, unless there is a crash. Changes d0-d3/d5-d6/a0-a2
smoke_update:
	moveq	#0,d3				; d3 = which way new smoke goes, or 0
	tst.b	playing
	beq.s	.no_skid
	cmp.w	#SMOKE_SPEED,speed
	blt.s	.no_skid
	move.w	road_x,d0			; not on the grass
	bpl.s	.right
	neg.w	d0
.right:
	cmp.w	#ROAD_EDGE,d0
	bgt.s	.no_skid
	move.w	lean,d0
	move.w	bend,d1
	moveq	#-1,d2
	tst.w	d1
	bpl.s	.right_bend
	neg.w	d0
	neg.w	d1
	moveq	#1,d2
.right_bend:
	cmp.w	#SMOKE_BEND,d1
	blt.s	.no_skid
	cmp.w	#SMOKE_LEAN,d0
	blt.s	.no_skid
	move.w	d2,d3
.no_skid:
	tst.w	d3
	sne	skids
	move.w	ticks,d5
	tst.w	splash				; through a puddle, or fast in the rain: spray, to one side and then the other
	beq.s	.no_splash
	sub.w	d5,splash
	bpl.s	.spray
	clr.w	splash
.spray:
	tst.w	d3
	bne.s	.no_spray
	moveq	#1,d3
	tst.w	smoke_side
	bmi.s	.no_spray
	moveq	#-1,d3
	bra.s	.no_spray
.no_splash:
	tst.b	playing
	beq.s	.no_spray
	cmp.w	#WEATHER_RAIN,weather
	bne.s	.no_spray
	cmp.w	#SPRAY_SPEED,speed
	blt.s	.no_spray
	tst.b	fast_machine			; (an A500 drops one frame in thirty for it, so there it is only for 25HZ RICH, and puddles)
	bne.s	.spray
	tst.b	rich_now
	bne.s	.spray
.no_spray:
	move.w	smoke_wait(pc),d0
	sub.w	d5,d0
	bpl.s	.waiting
	moveq	#0,d0
.waiting:
	move.w	d0,smoke_wait

	lea	smoke(pc),a0
	lea	overlays,a1
	moveq	#2-1,d6
.puff:
	clr.l	ov_entry(a1)
	move.w	sm_age(a0),d0
	add.w	d5,d0
	cmp.w	#SMOKE_TIME,d0
	blt.s	.show
	move.w	#SMOKE_TIME,sm_age(a0)
	tst.w	d3				; a new one?
	beq.s	.next
	tst.w	smoke_wait
	bne.s	.next
	move.w	#SMOKE_TIME/2,smoke_wait
	move.w	d3,sm_side(a0)
	move.w	d3,smoke_side
	moveq	#0,d0
.show:
	move.w	d0,sm_age(a0)
	move.w	d0,d1				; away from the tyre, and up a little
	add.w	d1,d1
	add.w	#TYRE,d1
	muls	sm_side(a0),d1
	add.w	#SCREEN_W/2,d1
	move.w	d1,ov_x(a1)
	move.w	d0,d1
	lsr.w	#2,d1				; (SMOKE_FRAME) d1 = frame
	move.w	#RIDER_LINE+2,d2
	sub.w	d1,d2
	move.w	d2,ov_y(a1)
	lsl.w	#5,d1				; (LADDER_ENTRY)
	lea	puff_frames,a2
	add.w	d1,a2
	move.l	a2,ov_entry(a1)
.next:
	lea	PUFF(a0),a0
	lea	OVERLAY(a1),a1
	dbra	d6,.puff
	rts

smoke:		dc.w	SMOKE_TIME,1,SMOKE_TIME,1
smoke_side:	dc.w	1				; of the last puff
smoke_wait:	dc.w	0				; until the next puff may start
