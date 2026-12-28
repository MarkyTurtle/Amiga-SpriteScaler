; works.s - roadworks: one lane of a stage closed by a row of cones, with barriers behind them
;
; Everything is worked out from the distance, like the signs before bends. A barrier is an obstacle like any other. A cone is not: it is knocked over, the bike
; wobbles and loses some speed. The rivals know about it, and move over in time (rivals.s).

WORKS_PLACE	equ	7				; where they are
CONE_SPACE	equ	230
CONES		equ	18
WORKS_LENGTH	equ	CONES*CONE_SPACE
CONE_LINE	equ	40				; from the middle of the road
WORKS_OPEN	equ	14				; how far to that side the rivals may go
WORKS_WARNING	equ	2700				; they start to move over so long before
CONE_HALF	equ	15				; of a cone and the bike
CONE_SLOWS	equ	6
FIRST_BLOCK	equ	5				; a barrier after this many cones, and then again
BLOCK_X		equ	88
BLOCK_HALF	equ	27

; how far is it? Called when travelled is up to date. in: d4.w = distance this time. Changes d0-d3/a0
works_update:
	sf	works_on
	cmp.w	#WORKS_PLACE,place
	bne	.none
	move.l	checkpoint,d0
	sub.l	#STAGE_8-WORKS_AT,d0
	sub.l	travelled,d0
	move.l	d0,works_z			; distance to the first cone
	cmp.l	#WORKS_WARNING+FAR_AHEAD,d0
	bgt	.none
	cmp.l	#-WORKS_LENGTH,d0
	ble	.none
	st	works_on

	tst.b	playing				; has the bike gone over one?
	beq	.done
	tst.w	crash
	bne	.done
	moveq	#0,d1
	move.w	d4,d1
	move.l	#HIT_Z,d2
	sub.l	d0,d2				; d2 = how far the bike's front is past the first,
	bmi	.done
	divu	#CONE_SPACE,d2			; so this is the last that it has passed,
	move.l	d2,d3
	swap	d3
	cmp.w	d1,d3				; and was it this time?
	bge	.done
	cmp.w	#CONES,d2
	bge	.done
	bsr	cone_x
	move.w	camera_x,d1
	sub.w	d1,d0
	move.w	d0,d1
	bpl	.right
	neg.w	d1
.right:
	cmp.w	#CONE_HALF,d1
	bgt	.done
	move.l	cones_down,d3
	bset	d2,d3
	move.l	d3,cones_down
	move.w	speed,d1
	sub.w	#CONE_SLOWS,d1
	bpl	.slower
	moveq	#0,d1
.slower:
	move.w	d1,speed
	move.w	#BUMP_TIME,bump_time
	move.w	#-160,bump_push			; and it is pushed the other way
	tst.w	d0
	bpl	.done
	neg.w	bump_push
.done:
	rts
.none:
	clr.l	cones_down
	rts

; d2.w = which cone. out: d0.w = its x. The first ones close the lane little by little. Changes a0
cone_x:
	moveq	#CONE_LINE,d0
	cmp.w	#4,d2
	bge	.done
	lea	.taper(pc),a0
	move.b	(a0,d2.w),d0
.done:
	rts
.taper:	dc.b	124,100,78,58

; in: a0 = OBJECT, a1 = its place in hit_half, d7.w = objects left, d4.w as in place_signs. All moved on by what there is. Changes d0-d3/d5/a2
place_works:
	moveq	#0,d5				; d5 = which cone
	move.l	works_z,d1
	cmp.l	#Z_FAR,d1			; an arrow by the first
	bge	.done
	cmp.l	#Z_GONE,d1
	blt	.cone
	move.w	d1,ob_z(a0)
	add.w	d4,ob_z(a0)
	move.w	#SIGN_X,ob_x(a0)
	move.l	#chevron_left_ladder,ob_ladder(a0)
	move.w	#SIGN_HALF,(a1)+
	lea	OBJECT(a0),a0
	subq.w	#1,d7
.cone:
	tst.w	d7
	ble	.done
	cmp.l	#Z_FAR,d1
	bge	.done
	cmp.l	#Z_GONE,d1
	blt	.next
	move.l	cones_down,d0
	btst	d5,d0
	bne	.no_cone
	move.w	d5,d2
	move.l	a0,a2
	bsr	cone_x
	move.l	a2,a0
	move.w	d0,ob_x(a0)
	move.w	d1,ob_z(a0)
	add.w	d4,ob_z(a0)
	move.l	#set_area+CONE_7,d0
	add.l	set_area+set_ladders,d0
	move.l	d0,ob_ladder(a0)
	addq.l	#2,a1
	lea	OBJECT(a0),a0
	subq.w	#1,d7
	ble	.done
.no_cone:
	cmp.w	#FIRST_BLOCK,d5
	beq	.block
	cmp.w	#FIRST_BLOCK*2,d5
	beq	.block
	cmp.w	#FIRST_BLOCK*3,d5
	bne	.next
.block:
	move.w	#BLOCK_X,ob_x(a0)
	move.w	d1,ob_z(a0)
	add.w	d4,ob_z(a0)
	move.l	#set_area+ROADBLOCK_7,d0
	add.l	set_area+set_ladders,d0
	move.l	d0,ob_ladder(a0)
	move.w	#BLOCK_HALF,(a1)+
	lea	OBJECT(a0),a0
	subq.w	#1,d7
.next:
	add.l	#CONE_SPACE,d1
	addq.w	#1,d5
	cmp.w	#CONES,d5
	blt	.cone
.done:
	rts

works_z:	dc.l	0
cones_down:	dc.l	0				; a bit for each
works_on:	dc.b	0
	even
