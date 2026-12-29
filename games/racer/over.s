; over.s - gateways across the road: stone, rock, ice, and whatever else the block kits have (blocks.py)
;
; They stand at certain distances in each stage, wherever the machine has the kit: some sets have room for it, and for the others it comes with the second of the two that are for more memory.
; A leg can be hit, if one rides far enough out on the grass. What is in hit_half then is less than -1: the opening, not the thing.

OVER_HALF	equ	163				; the bike fits through up to so far from the middle
OVER_LEAST	equ	165				; nearer than this it is past

; in: a0 = OBJECT, a1 = its place in hit_half, d7.w = objects left, d4.w as in place_signs. All moved on if there is one. Changes d0-d2/a3
place_over:
	sf	over_seen
	tst.l	over_ladder
	beq	.none
	move.w	place,d2
	cmp.w	set_loaded,d2
	bne	.none
	move.w	d2,d0
	mulu	#6,d0
	lea	stage_table,a3
	move.l	(a3,d0.w),d1
	add.l	travelled,d1
	sub.l	checkpoint,d1			; d1 = how far into the stage
	mulu	#OVERS*2,d2
	lea	over_at(pc),a3
	add.w	d2,a3
	moveq	#OVERS-1,d2
.next:
	moveq	#0,d0
	move.w	(a3)+,d0
	beq	.none
	sub.l	d1,d0
	cmp.l	#OVER_LEAST,d0
	blt	.not_this
	cmp.l	#Z_FAR,d0
	bge	.none
	add.w	d4,d0
	move.w	d0,ob_z(a0)
	clr.w	ob_x(a0)
	move.l	over_ladder(pc),ob_ladder(a0)
	move.w	#-OVER_HALF,(a1)+
	st	over_seen
	lea	OBJECT(a0),a0
	subq.w	#1,d7
	rts
.not_this:
	dbra	d2,.next
.none:
	rts

over_seen:	dc.b	0				; is there one now?
	even
over_ladder:	dc.l	0				; the gateway's LADDER_ENTRYs, or 0 if it is not there
OVERS		equ	3
over_at:						; for each place, from its start. Not where there is a tunnel, cones or a fork, and at least Z_FAR apart
	dc.w	13000,30000,49000
	dc.w	12000,28000,58000
	dc.w	12000,30000,48000
	dc.w	15500,33000,47000
	dc.w	13000,24000,49000
	dc.w	14000,33000,52000
	dc.w	0,0,0
	dc.w	15000,30000,56000
	dc.w	19000,33000,63000
	dc.w	21500,64000,0
	dc.w	14000,32000,57000
	dc.w	14000,44000,57000
	dc.w	14000,32000,0
	dc.w	14000,32000,0
	dc.w	14000,40000,57000
	dc.w	14000,32000,57000
