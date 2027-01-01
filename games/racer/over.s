; over.s - gateways across the road: stone, rock, ice, and whatever else the block kits have (blocks.py)
;
; They stand in rows, one behind the other, at certain distances in each stage, but only on a fast machine: each is many images, and an A500 would slow down for it. The kit comes with the second of the two parts
; of the scenery that are for more memory. While a long row goes by there is less beside the road.
; A leg can be hit, if one rides far enough out on the grass. What is in hit_half then is less than -1: the opening, not the thing.

OVER_HALF	equ	163				; the bike fits through up to so far from the middle
OVER_LEAST	equ	136				; nearer than this it is past

; in: a0 = OBJECT, a1 = its place in hit_half, d7.w = objects left, d4.w as in place_signs. All moved on if there is one. Changes d0-d3/a3
place_over:
	tst.l	over_ladder
	beq	.none
	bsr	over_rows
	bne	.none
	move.w	#OVERS-1,over_rows_left
.next:
	moveq	#0,d0
	move.w	(a3)+,d0
	beq	.none
	sub.l	d1,d0				; d0 = how far to the first of them
	move.w	(a3)+,d3
	move.w	(a3)+,over_space+2
	tst.b	fast_machine
	beq	.slow
	tst.b	rich_now
	beq	.one
	mulu	over_space+2(pc),d3		; as long a row, but closer together
	divu	#RICH_SPACE,d3
	move.w	#RICH_SPACE,over_space+2
	bra	.one
.slow:
	cmp.w	#OVER_WIDE,place		; the red ones are the widest: as long a row, with two for every three
	bne	.one
	cmp.w	#640,over_space+2
	bne	.one
	moveq	#12-1,d3
	move.w	#960,over_space+2
.one:
	cmp.l	#Z_FAR,d0
	bge	.none
	cmp.l	#OVER_LEAST,d0
	blt	.not_this
	move.l	travelled,d2			; not one that should have been seen before its pictures were there
	add.l	d0,d2
	cmp.l	over_from(pc),d2
	blt	.not_this
	tst.w	d7
	beq	.none
	move.w	d0,ob_z(a0)
	add.w	d4,ob_z(a0)
	clr.w	ob_x(a0)
	move.l	over_ladder(pc),ob_ladder(a0)
	move.w	#-OVER_HALF,(a1)+
	lea	OBJECT(a0),a0
	subq.w	#1,d7
.not_this:
	add.l	over_space(pc),d0
	dbra	d3,.one
	subq.w	#1,over_rows_left
	bpl	.next
.none:
	rts

; is a long row near? Then half_scenery is set, from a little before its first gateway comes into view until the last one has. Called when travelled is up to date. Changes d0-d3/a3
over_update:
	sf	half_scenery
	tst.l	over_ladder
	beq	.not_there
	bsr	over_rows
	bne	.none
	add.l	#Z_FAR,d1			; what comes into view now
	moveq	#OVERS-1,d2
.next:
	moveq	#0,d0
	move.w	(a3)+,d0
	beq	.none
	move.w	(a3)+,d3
	mulu	(a3)+,d3			; d3 = how long the row is
	cmp.l	#OVER_LONG,d3
	blt	.not_this
	sub.l	d1,d0
	cmp.l	#OVER_EARLY,d0
	bge	.none
	add.l	d3,d0
	bmi	.not_this
	st	half_scenery
	rts
.not_this:
	dbra	d2,.next
.none:
	rts
.not_there:
	move.l	travelled,d0			; what comes into view from now on
	add.l	#Z_FAR,d0
	move.l	d0,over_from
	rts

; the rows of this stage. out: a3 = them, d1.l = how far into the stage the player is. Z clear: they are not known yet. Changes d0/d2
over_rows:
	move.w	place,d2
	lea	stage_table,a3
	move.w	d2,d0
	mulu	#6,d0
	move.l	(a3,d0.w),d1
	add.l	travelled,d1
	sub.l	checkpoint,d1
	move.w	d2,d0
	mulu	#OVERS*OVER_ROW,d0
	lea	over_at(pc),a3
	add.w	d0,a3
	cmp.w	set_loaded,d2
	rts

over_space:	dc.l	0
over_from:	dc.l	0				; no gateway is nearer to the start of the race than this
over_rows_left:	dc.w	0
half_scenery:	dc.b	0
	even
over_ladder:	dc.l	0				; the gateway's LADDER_ENTRYs, or 0 if it is not there
OVERS		equ	3
OVER_ROW	equ	6				; bytes for each
OVER_WIDE	equ	8				; the place where a long row (18, 640 apart) is too much for an A500: Japan
OVER_LONG	equ	3000				; a row from this length on needs room
OVER_EARLY	equ	900				; how long before it the scenery gets less: what is in view then is past when the row is near
; \1 = place of the first, from the start of the stage; \2 = how many; \3 = from one to the next
OVER	macro
	ifne	\1
	dc.w	\1,\2-1,\3
	else
	dc.w	0,0,0
	endc
	endm
over_at:						; for each place. Not where there is a tunnel, a bridge, cones or a fork, and the rows at least Z_FAR apart
	OVER	12000,3,960
	OVER	22000,3,960
	OVER	49000,10,640
	OVER	12000,3,960
	OVER	28000,3,960
	OVER	57000,14,640
	OVER	12000,3,960
	OVER	30000,3,960
	OVER	48000,3,960
	OVER	14000,3,960
	OVER	30000,3,960
	OVER	48000,12,640
	OVER	13000,3,960
	OVER	24000,3,960
	OVER	49000,12,640
	OVER	14000,3,960
	OVER	33000,3,960
	OVER	52000,3,960
	OVER	0,0,0
	OVER	0,0,0
	OVER	0,0,0
	OVER	17000,13,640			; (they come last from the disk, and this is the second stage)
	OVER	44000,16,640
	OVER	58000,14,640
	OVER	19000,3,960
	OVER	33000,3,960
	OVER	62500,18,640
	OVER	21500,3,960
	OVER	64000,3,960
	OVER	0,0,0
	OVER	12000,16,640
	OVER	32000,3,960
	OVER	57000,3,960
	OVER	14000,3,960
	OVER	44000,3,960
	OVER	57000,3,960
	OVER	15000,3,960
	OVER	33000,3,960
	OVER	54000,12,640
	OVER	14000,3,960
	OVER	32000,3,960
	OVER	45000,12,640
	OVER	14000,3,960
	OVER	40000,3,960
	OVER	57000,3,960
	OVER	14000,3,960
	OVER	32000,3,960
	OVER	57000,3,960
	OVER	14000,3,960
	OVER	28000,3,960
	OVER	52000,14,640
	OVER	14000,3,960
	OVER	24000,3,960
	OVER	52000,12,640
	OVER	13000,3,960
	OVER	30000,12,640
	OVER	52000,10,640
	OVER	14000,3,960
	OVER	36000,3,960
	OVER	52000,8,640
	OVER	22000,3,960
	OVER	36000,16,640
	OVER	62000,3,960
	OVER	14000,3,960
	OVER	36000,3,960
	OVER	58000,10,640
	OVER	15500,3,960
	OVER	33000,3,960
	OVER	47000,3,960
	OVER	14000,3,960
	OVER	32000,3,960
	OVER	0,0,0
	OVER	14000,3,960
	OVER	34000,3,960
	OVER	50000,10,640
