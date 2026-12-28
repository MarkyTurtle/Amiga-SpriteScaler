; storm.s - a sandstorm partway through the desert. It builds, blows for a while, and clears
;
; The colours go over to the set's others, slowly: the horizon disappears, and the road further ahead. What stands there is not shown any more (view_far). Streaks of sand come across
; in the sprites (weather.s). The wind pushes the bike to the left, in gusts. And there are drifts on the road, which slow it.
;
; All of that depends on the distance alone, so the storm is the same every time.

STORM_PLACE	equ	1
STORM_STEP	equ	26				; fiftieths for each step of the colours
STORM_SEES	equ	1250				; how far, at its worst
STORM_GROWS	equ	3200				; distance until it is at its worst
DRIFT_HALF	equ	34				; of a drift and the bike
DRIFT_SLOWS	equ	7
DRIFTS		equ	13

; how far into it is he? Called when travelled is up to date. in: d4.w = distance this time. Changes d0-d3/a0-a1
storm_update:
	sf	storm_on
	clr.l	side_wind
	cmp.w	#STORM_PLACE,place
	bne	.none
	tst.w	phase
	beq	.none
	move.l	#STAGE_2-STORM_AT,d1
	move.l	#STORM_LENGTH,d2
	move.w	#STORM_GROWS,d3
	move.w	#STORM_SEES,d0
	bsr	weather_part			; d2 = how strong, up to STORM_GROWS
	bmi	.none
	st	storm_on
	move.w	d0,storm_at
	move.w	storm_at(pc),d1			; the wind
	lsr.w	#8,d1
	lsr.w	#1,d1
	and.w	#15,d1
	add.w	d1,d1
	lea	gusts(pc),a0
	move.w	(a0,d1.w),d1
	mulu	d2,d1
	divu	#STORM_GROWS,d1
	move.w	d1,gust
	tst.b	playing
	beq	.done
	tst.w	crash
	bne	.done
	move.w	speed,d0			; it cannot move a bike that stands still
	cmp.w	#16,d0
	bge	.moving
	mulu	d0,d1
	lsr.w	#4,d1
.moving:
	ext.l	d1
	neg.l	d1
	move.l	d1,side_wind

	lea	drifts(pc),a0			; has the bike run into a drift?
	moveq	#DRIFTS-1,d2
	moveq	#0,d3
	move.w	d4,d3
.drift:
	moveq	#0,d0
	move.w	(a0)+,d0
	move.w	(a0)+,d1
	sub.w	storm_at(pc),d0
	bls	.next
	cmp.w	#HIT_Z,d0
	bhi	.done
	add.w	d3,d0
	cmp.w	#HIT_Z,d0
	bls	.next
	sub.w	camera_x,d1
	bpl	.right
	neg.w	d1
.right:
	cmp.w	#DRIFT_HALF,d1
	bgt	.next
	move.w	speed,d0
	sub.w	#DRIFT_SLOWS,d0
	bpl	.slower
	moveq	#0,d0
.slower:
	move.w	d0,speed
	move.w	#BUMP_TIME,bump_time
	clr.w	bump_push
.next:
	dbra	d2,.drift
.done:
	rts
.none:
	rts

; something that builds, stays and clears, for a part of a stage: the other colours, and how far one can see
; in: d1.l = from its beginning to the end of the stage, d2.l = how long it is, d3.w = how much of that it builds, and clears, d0.w = how far one can see at its worst
; out: d0.w = how far into it, d2.w = how strong, up to d3; or N set if not in it. Changes d1/d3/d5
weather_part:
	move.w	d0,d5
	move.l	travelled,d0
	add.l	d1,d0
	sub.l	checkpoint,d0			; d0 = distance since it began,
	bmi	.not_in_it
	sub.l	d0,d2				; and d2 = to its end
	bmi	.not_in_it
	ext.l	d3
	cmp.l	d3,d2
	blt	.clearing
	move.w	#1,look_wanted
.clearing:
	move.w	#STORM_STEP,look_time
	cmp.l	d0,d2
	ble	.nearer_end
	move.l	d0,d2
.nearer_end:
	cmp.l	d3,d2
	ble	.not_worst
	move.l	d3,d2
.not_worst:
	sub.w	#Z_FAR,d5			; (less than 0)
	muls	d2,d5
	divs	d3,d5
	add.w	#Z_FAR,d5
	move.w	d5,view_far
	tst.w	d2				; (never less than 0)
	rts
.not_in_it:
	moveq	#-1,d1
	rts

; in: a0 = OBJECT, a1 = its place in hit_half, d7.w = objects left, d4.w as in place_signs. All moved on by what there is. Changes d0-d2/a3
place_drifts:
	tst.b	storm_on
	beq	.done
	cmp.w	#STORM_PLACE,set_loaded
	bne	.done
	lea	drifts(pc),a3
	moveq	#DRIFTS-1,d2
.drift:
	move.w	(a3)+,d0
	move.w	(a3)+,d1
	sub.w	storm_at(pc),d0
	bls	.next
	cmp.w	#Z_GONE,d0
	bls	.next
	cmp.w	#Z_FAR,d0
	bhs	.done
	add.w	d4,d0
	move.w	d0,ob_z(a0)
	move.w	d1,ob_x(a0)
	move.l	#set_area+DRIFT_1,d0
	add.l	set_area+set_ladders,d0
	move.l	d0,ob_ladder(a0)
	addq.l	#2,a1
	lea	OBJECT(a0),a0
	subq.w	#1,d7
	beq	.done
.next:
	dbra	d2,.drift
.done:
	rts

; how far into the storm, and x: always with room to pass
drifts:
	dc.w	4300,70, 6100,-75, 7300,20, 9000,-80, 9900,85, 11600,-30, 12800,70, 14300,-70, 15100,75, 16700,0, 18300,-80, 19000,80, 20600,-40
gusts:	dc.w	260,300,420,640,760,700,520,340,240,220,360,560,820,780,460,300		; pixels sideways in a fiftieth, in 1/256
gust:		dc.w	0
storm_at:	dc.w	0
storm_on:	dc.b	0
	even
