; hazards.s - what lies on the road: ice, oil, puddles, wet leaves, and rocks that have come down
;
; Each kind is only where it belongs, and at the same distances every time (hazard_at): not in a sharp bend, a tunnel or on a bridge, and always with room to pass. Its picture comes with the stage.
; Ice, oil and leaves take the grip away for a moment: the bike slides on to the side it is on. A puddle costs a little speed, and it splashes. Only rocks are a crash, like anything beside the road. The rivals
; know where they are, and ride through the rest.

HAZARD_HALF	equ	33				; of one and the bike
ROCK_HALF	equ	23				; of what can be hit
ROCK_WARNING	equ	1500				; the rivals move over so long before one,
ROCK_OPEN	equ	50				; and stay so far to its side of the middle

	rsreset
hk_push		rs.w	1				; sideways in a fiftieth, in 1/256 of a pixel. 0: it is an obstacle
hk_time		rs.w	1				; for how long,
hk_slows	rs.w	1				; how much speed it takes,
hk_splash	rs.w	1				; for how long there is spray,
hk_sound	rs.w	1				; and what it sounds like, from hazard_kinds

; Called when travelled is up to date. in: d4.w = distance this time. Changes d0-d3/a0-a3
hazard_update:
	sf	rocks_on
	clr.l	hazard_ladder
	tst.w	phase
	beq	.none
	lea	hazard_at(pc),a3
	move.w	place,d2
	cmp.w	set_loaded,d2
	bne	.none
.find:
	move.w	(a3)+,d0
	bmi	.none
	cmp.w	d0,d2
	beq.s	.found
	addq.l	#6,a3				; to the next place
.skip:
	tst.w	(a3)+
	beq.s	.find
	addq.l	#2,a3
	bra.s	.skip
.found:
	lea	hazard_kinds(pc),a2
	add.w	(a3)+,a2
	move.l	(a3)+,d0
	add.l	#set_area,d0
	add.l	set_area+set_ladders,d0
	move.l	d0,hazard_ladder
	move.l	a2,hazard_kind
	move.l	a3,hazard_list
	mulu	#6,d2
	lea	stage_table,a0
	move.l	(a0,d2.w),d1
	add.l	travelled,d1
	sub.l	checkpoint,d1
	move.l	d1,hazard_from			; how far into the stage he is

.next:
	moveq	#0,d0
	move.w	(a3)+,d0
	beq	.none
	move.w	(a3)+,d3
	sub.l	d1,d0				; d0 = how far to it
	cmp.l	#-100,d0
	blt.s	.next
	cmp.l	#Z_FAR+ROCK_WARNING,d0
	bgt	.none
	tst.w	hk_push(a2)
	bne.s	.passable
	move.w	d0,rock_z			; the next one, for the rivals
	move.w	d3,rock_x
	st	rocks_on
.none:
	rts
.passable:
	cmp.l	#HIT_Z,d0
	bgt.s	.none
	moveq	#0,d2
	move.w	d4,d2
	add.l	d0,d2
	cmp.l	#HIT_Z,d2			; has the bike come to it in this step?
	ble.s	.next
	tst.b	playing
	beq.s	.none
	tst.w	crash
	bne.s	.none
	move.w	camera_x,d0
	sub.w	d3,d0
	move.w	hk_push(a2),d2			; to the side it is on
	tst.w	d0
	bpl.s	.right
	neg.w	d0
	neg.w	d2
.right:
	cmp.w	#HAZARD_HALF,d0
	bgt.s	.next
	move.w	d2,bump_push
	move.w	hk_time(a2),bump_time
	move.w	hk_splash(a2),splash
	move.w	speed,d0
	sub.w	hk_slows(a2),d0
	bpl.s	.slower
	moveq	#0,d0
.slower:
	move.w	d0,speed
	lea	hazard_kinds(pc),a0
	add.w	hk_sound(a2),a0
	bra	fx_play

; in: a0 = OBJECT, a1 = its place in hit_half, d7.w = objects left, d4.w as in place_signs. All moved on by what there is. Changes d0-d2/a2-a3
place_hazards:
	tst.l	hazard_ladder
	beq.s	.done
	move.l	hazard_list(pc),a3
	move.l	hazard_kind(pc),a2
.next:
	moveq	#0,d0
	move.w	(a3)+,d0
	beq.s	.done
	move.w	(a3)+,d1
	sub.l	hazard_from(pc),d0
	cmp.l	#Z_GONE,d0
	ble.s	.next
	cmp.l	#Z_FAR,d0
	bge.s	.done
	tst.w	d7
	beq.s	.done
	add.w	d4,d0
	move.w	d0,ob_z(a0)
	move.w	d1,ob_x(a0)
	move.l	hazard_ladder(pc),ob_ladder(a0)
	tst.w	hk_push(a2)
	bne.s	.passable
	move.w	#ROCK_HALF,(a1)
.passable:
	addq.l	#2,a1
	lea	OBJECT(a0),a0
	subq.w	#1,d7
	bra.s	.next
.done:
	rts

hazard_ladder:	dc.l	0				; its LADDER_ENTRYs, or 0 if there is none here
hazard_kind:	dc.l	0
hazard_list:	dc.l	0
hazard_from:	dc.l	0
rock_z:		dc.w	0				; the next one: how far ahead,
rock_x:		dc.w	0
splash:		dc.w	0				; spray for so many fiftieths: smoke.s
rocks_on:	dc.b	0				; is there one?
	even

hazard_kinds:
hk_slippery	equ	*-hazard_kinds
	dc.w	430,34,0,0,fx_slide-hazard_kinds
hk_leaves	equ	*-hazard_kinds
	dc.w	270,26,0,0,fx_slide-hazard_kinds
hk_puddle	equ	*-hazard_kinds
	dc.w	110,14,4,22,fx_splash-hazard_kinds
hk_rocks	equ	*-hazard_kinds
	dc.w	0,0,0,0,0
; for each: place, kind, picture; then how far into the stage and x of each, in order, and 0
hazard_at:
	dc.w	2,hk_slippery
	dc.l	HAZARD_2
	dc.w	17400,80, 18400,-75, 22000,-80, 22900,75, 31000,60, 45400,-70, 57000,85, 57900,-60, 0
	dc.w	4,hk_slippery
	dc.l	HAZARD_4
	dc.w	10200,-70, 16500,75, 24300,-80, 52000,70, 61600,-75, 62500,60, 0
	dc.w	9,hk_slippery
	dc.l	HAZARD_9
	dc.w	14400,75, 21800,-80, 22700,70, 63800,-75, 0
	dc.w	11,hk_slippery
	dc.l	HAZARD_11
	dc.w	26300,-75, 27200,80, 0
	dc.w	12,hk_rocks
	dc.l	HAZARD_12
	dc.w	12800,100, 17900,-100, 23000,100, 28100,-100, 29200,100, 41500,-100, 46600,100, 59400,-100, 0
	dc.w	13,hk_puddle
	dc.l	HAZARD_13
	dc.w	11200,-75, 19000,80, 34400,-70, 49600,75, 0
	dc.w	14,hk_puddle
	dc.l	HAZARD_14
	dc.w	9900,75, 16700,-80, 17500,70, 23500,-70, 42100,80, 52000,-75, 0
	dc.w	15,hk_leaves
	dc.l	HAZARD_15
	dc.w	14000,70, 19200,-80, 37500,75, 45000,-60, 49600,80, 54700,-75, 0
	dc.w	16,hk_puddle
	dc.l	HAZARD_16
	dc.w	14800,75, 23000,-75, 48500,70, 64500,-75, 0
	dc.w	17,hk_slippery
	dc.l	HAZARD_17
	dc.w	17500,75, 29900,-80, 44000,75, 0
	dc.w	18,hk_slippery
	dc.l	HAZARD_18
	dc.w	14800,-75, 25200,75, 42900,-75, 54200,80, 0
	dc.w	19,hk_rocks
	dc.l	HAZARD_19
	dc.w	18800,-100, 27000,100, 38000,-100, 39600,100, 55200,-100, 0
	dc.w	20,hk_slippery
	dc.l	HAZARD_20
	dc.w	19200,75, 38000,-75, 40000,60, 57000,-80, 0
	dc.w	21,hk_rocks
	dc.l	HAZARD_21
	dc.w	13200,100, 28300,-100, 44200,-100, 57500,100, 0
	dc.w	22,hk_puddle
	dc.l	HAZARD_22
	dc.w	30500,75, 39500,-75, 0
	dc.w	23,hk_rocks
	dc.l	HAZARD_23
	dc.w	18300,-100, 36900,100, 38000,-100, 0
	dc.w	24,hk_rocks
	dc.l	HAZARD_24
	dc.w	10700,100, 18300,-100, 31200,100, 46300,-100, 58800,100, 0
	dc.w	-1
