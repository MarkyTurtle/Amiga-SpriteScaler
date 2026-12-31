; bridge.s - a suspension bridge over water
;
; On it the ground is water. Its colours are put into the lines from one shore to the other after floor_update, so the shore comes nearer as everything does. The road is flat from
; where the bridge can be seen to its end: then row n is n lines below the horizon.
;
; The rest is drawn on the front playfield, before the objects, and needs no images: towers of rectangles, as a tunnel is (tunnel.s), and lines for the railings and cables. Those go
; from point to point, POST_SPACE apart, or twice that on a slow machine. At each there is a post, and what hangs from the cable. Nothing else stands beside the road from one shore to the other.
;
; All of it is worked out from the distance.

BRIDGE_SEEN	equ	4400				; from how far away
POST_SPACE	equ	512
RAIL_X		equ	194				; from the middle of the road
RAIL_HIGH	equ	46
LOWER_SEEN	equ	1100				; how near the lower railing has to be
POSTS_SEEN	equ	2100				; further away than this there are only cables and towers,
POSTS_SLOW	equ	1470				; or on a slow machine. At least a piece less than CABLES_FAR: the pieces clear the posts too
ONE_CLEAR	equ	1500
LINE_NEAR	equ	160				; the last piece ends here, outside the screen
THICK_NEAR	equ	700				; nearer than this, the railing is twice as thick
CABLES_FAR	equ	2500				; and a slow machine draws no cables further away than this
OVER_PIECES	equ	2				; for so many pieces after a tower the lines take away what is behind them

	rsreset
br_place	rs.w	1
br_from		rs.l	1				; from its start to the end of the stage
br_length	rs.w	1				; a multiple of POST_SPACE * 2
br_tower	rs.l	1				; boxes: from, to, bottom, top, planes. Before them, how far on those for a slow machine are, which have one shade and fewer beams
br_cable	rs.l	1				; for each point the height of the cable, | 1 where there is a tower: that has to be an even point
BRIDGE		rs.b	0
bridges:
	dc.w	0					; by the beach
	dc.l	STAGE_1-BRIDGE_1_AT
	dc.w	BRIDGE_1_LENGTH
	dc.l	tower_red,cable_long
	dc.w	7					; and in Wales
	dc.l	STAGE_8-BRIDGE_8_AT
	dc.w	BRIDGE_8_LENGTH
	dc.l	tower_stone,cable_short
	dc.w	8					; and in Japan
	dc.l	STAGE_9-BRIDGE_9_AT
	dc.w	BRIDGE_9_LENGTH
	dc.l	tower_white,cable_short
	dc.w	11					; over a fjord
	dc.l	STAGE_12-BRIDGE_12_AT
	dc.w	BRIDGE_12_LENGTH
	dc.l	tower_red,cable_short
	dc.w	14					; and in London
	dc.l	STAGE_15-BRIDGE_15_AT
	dc.w	BRIDGE_15_LENGTH
	dc.l	tower_stone,cable_short
	dc.w	16					; and in Venice
	dc.l	STAGE_17-BRIDGE_17_AT
	dc.w	BRIDGE_17_LENGTH
	dc.l	tower_white,cable_short
	dc.w	-1

; how far is it? Called when travelled is up to date, after tunnel_update. in: d4.w = distance this time. Changes d0-d3/a0
bridge_update:
	clr.w	bridge_on
	tst.w	phase
	beq	.none
	lea	bridges(pc),a0
	move.w	place,d2
.find:
	move.w	(a0),d0
	bmi	.none
	cmp.w	d0,d2
	beq	.found
	lea	BRIDGE(a0),a0
	bra	.find
.found:
	move.w	set_loaded,d0			; (its colours are needed)
	cmp.w	d0,d2
	bne	.none
	move.l	checkpoint,d0
	sub.l	br_from(a0),d0
	sub.l	travelled,d0			; d0 = distance to its start,
	cmp.l	#BRIDGE_SEEN,d0
	bge	.none
	moveq	#0,d1
	move.w	br_length(a0),d1
	add.l	d0,d1				; d1 = and to its end
	cmp.l	#HIT_Z,d1
	ble	.none
	move.l	d0,bridge_z
	move.l	a0,bridge_now
	move.w	#1,bridge_on
	cmp.l	#Z_FAR,d0			; nothing new beside the road
	bge	.scenery
	cmp.l	#Z_FAR-100,d1
	blt	.scenery
	st	no_scenery
.scenery:
	move.l	d0,d3
	move.l	d1,d0				; which rows are over the water?
	bsr	row_at
	move.w	d0,water_from
	move.l	d3,d0
	bsr	row_at
	move.w	d0,water_to
	move.l	d3,d0
	cmp.l	#HIT_Z,d0
	ble	at_the_wall
.none:
	rts

; the colour of the water. Called when a new copper list is complete. Changes d0-d3/d5-d7/a0-a2
bridge_water:
	tst.w	bridge_on
	beq	tunnel_daylight			; (never both)
	move.w	water_from(pc),d0
	move.w	water_to(pc),d7
	sub.w	d0,d7
	ble	.done
	move.l	back_copper,a0
	add.w	#copper_head_end-copper_head+(HORIZON-FLOOR_FIRST)*FLOOR_COPPER+fc_colour0+2,a0
	move.w	d0,d1
	mulu	#FLOOR_COPPER,d1
	add.w	d1,a0
	move.w	d0,d1
	add.w	d1,d1
	add.w	d1,d1
	move.l	road_floor+fl_rows,a1
	add.w	d1,a1
	lea	set_area,a2
	add.l	set_water(a2),a2
	move.w	(a2)+,d3			; d3 = foam
	add.w	d1,a2
	move.w	camera_z,d2
	move.l	a0,-(sp)
	moveq	#FAR_ROWS,d1
	sub.w	d0,d1				; d1 = rows with colours of their own
	ble	.near
	sub.w	d1,d7
	bge	.far_count
	add.w	d7,d1
	moveq	#0,d7
.far_count:
	subq.w	#1,d1
.far:
	move.w	(a1),d0
	addq.l	#4,a1
	add.w	d2,d0
	tst.b	d0				; the band, as in floor.s
	bmi.s	.far_odd
	move.w	(a2),(a0)
	bra.s	.far_next
.far_odd:
	move.w	2(a2),(a0)
.far_next:
	addq.l	#4,a2
	lea	FLOOR_COPPER(a0),a0
	dbra	d1,.far
.near:
	lea	set_area,a2
	add.l	set_water(a2),a2
	move.l	FAR_ROWS*4+2(a2),d1		; four rows at a time: a band is longer than that
	move.w	d7,-(sp)
	lsr.w	#2,d7
	bra.s	.next_four
.four:
	move.w	(a1),d0
	add.w	d2,d0
	move.w	3*4(a1),d5
	add.w	d2,d5
	eor.b	d0,d5
	bmi.s	.a_change
	lea	4*4(a1),a1
	tst.b	d0
	bmi.s	.all_odd
	swap	d1
	move.w	d1,(a0)
	move.w	d1,FLOOR_COPPER(a0)
	move.w	d1,2*FLOOR_COPPER(a0)
	move.w	d1,3*FLOOR_COPPER(a0)
	swap	d1
	bra.s	.four_done
.all_odd:
	move.w	d1,(a0)
	move.w	d1,FLOOR_COPPER(a0)
	move.w	d1,2*FLOOR_COPPER(a0)
	move.w	d1,3*FLOOR_COPPER(a0)
.four_done:
	lea	4*FLOOR_COPPER(a0),a0
.next_four:
	dbra	d7,.four
	moveq	#3,d6
	and.w	(sp)+,d6			; and what is left
	bsr.s	.some
	bra.s	.shores
.a_change:
	moveq	#4,d6
	pea	.next_four(pc)
.some:						; d6 rows, one by one
	subq.w	#1,d6
	bmi.s	.none_left
.row:
	move.w	(a1),d0
	addq.l	#4,a1
	add.w	d2,d0
	tst.b	d0
	bmi.s	.odd
	swap	d1
	move.w	d1,(a0)
	swap	d1
	bra.s	.next
.odd:
	move.w	d1,(a0)
.next:
	lea	FLOOR_COPPER(a0),a0
	dbra	d6,.row
.none_left:
	rts
.shores:
	cmp.w	#ALL_ROWS,water_to
	bge	.no_near_shore
	move.w	d3,-FLOOR_COPPER(a0)
.no_near_shore:
	move.l	(sp)+,a0
	cmp.w	#FIRST_ROW,water_from
	ble	.done
	move.w	d3,(a0)
.done:
	rts

; before the objects. in: as draw_tunnel
draw_bridge:
	sf	over_light
	clr.w	over_left
	bsr	fill_ready
	move.l	#POST_SPACE,d0
	tst.b	big_things
	bne	.all_posts
	add.w	d0,d0				; every other one is enough for a slow machine
.all_posts:
	move.l	d0,post_space
	move.w	#POSTS_SEEN,posts_from
	tst.b	big_things
	bne	.posts_far
	move.w	#POSTS_SLOW,posts_from
.posts_far:
	lsr.w	#8,d0
	move.w	d0,cable_step
	move.l	bridge_now(pc),a3
	move.l	bridge_z(pc),d5			; the furthest point that can be seen
	moveq	#0,d6
	move.w	br_length(a3),d6
	move.l	br_cable(a3),a5
	move.l	d6,d0
	lsr.w	#8,d0				; (POST_SPACE / 2)
	add.w	d0,a5
	add.l	d6,d5
.nearer:
	cmp.l	#BRIDGE_SEEN,d5
	blt	.first
	sub.l	post_space(pc),d5
	sub.w	cable_step(pc),a5
	sub.w	post_space+2(pc),d6
	bpl	.nearer
	bra	.done
.first:
	cmp.l	#LINE_NEAR,d5
	ble	.done
	move.w	(a5),d3
	bsr	bridge_point
.point:						; d5 = distance of a point, d6 = how far it is into the bridge, a5 = its height
	movem.l	d5-d6/a5,-(sp)
	subq.w	#1,over_left
	sge	over_light
	btst	#0,1(a5)
	beq	.no_tower
	bsr	draw_tower
	move.w	#OVER_PIECES,over_left
	tst.b	big_things
	bne	.no_tower
	subq.w	#1,over_left
.no_tower:
	cmp.w	posts_from(pc),d5
	bge	.no_posts
	bsr	draw_posts
.no_posts:
	movem.l	(sp)+,d5-d6/a5
	tst.w	d6
	ble	.done				; that was the first
	movem.w	point(pc),d0-d3			; the next one, nearer
	movem.w	d0-d3,point_before
	move.l	d5,d7				; d7 = distance of this one
	sub.w	cable_step(pc),a5
	move.w	(a5),d3
	sub.w	post_space+2(pc),d6
	sub.l	post_space(pc),d5
	cmp.l	#LINE_NEAR,d5
	bgt	.whole
	move.w	#LINE_NEAR,d0			; only a part of the piece
	sub.w	d5,d0
	move.w	cable_step(pc),d1
	move.w	(a5,d1.w),d1
	sub.w	d3,d1
	muls	d0,d1
	divs	post_space+2(pc),d1
	add.w	d1,d3
	move.l	#LINE_NEAR,d5
	moveq	#0,d6
	movem.l	d5-d7/a5,-(sp)
	bsr	bridge_point
	bsr	draw_piece
	movem.l	(sp)+,d5-d7/a5
	bra	.done
.whole:
	movem.l	d5-d7/a5,-(sp)
	bsr	bridge_point
	bsr	draw_piece
	bsr	fill_ready
	movem.l	(sp)+,d5-d7/a5
	bra	.point
.done:
	sf	over_light
	bra	fill_ready

; everything from now on is at this distance. in: d5.l, d3.w = height of the cable. out: point, ground. Changes d0-d3
bridge_point:
	move.w	d3,-(sp)
	move.l	d5,d0
	bsr	tunnel_scale
	move.w	#BRIDGE_SEEN,d0			; far away it comes up from behind the horizon
	sub.w	d5,d0
	lsr.w	#2,d0
	cmp.w	#256,d0
	bge	.risen
	mulu	rise(pc),d0
	lsr.l	#8,d0
	move.w	d0,rise
.risen:
	move.w	(sp)+,d3
	move.w	#-RAIL_X,d0
	move.w	#RAIL_X,d1
	moveq	#RAIL_HIGH,d2
	move.l	d5,-(sp)
	bsr	world_box
	move.l	(sp)+,d5
	movem.w	d0-d3,point			; left, right, cable, railing
	move.w	ground(pc),d0
	move.w	ground_now(pc),ground_before
	move.w	d0,ground_now
	rts

; from point_before to the point: cables, railings. d7.l = distance of the further one. Changes d0-d7/a0/a2
draw_piece:
	cmp.l	#CABLES_FAR,d7
	blt	.near_enough
	tst.b	big_things
	bne	.near_enough
	rts
.near_enough:
	cmp.l	#ONE_CLEAR,d7
	blt	.each_side
	lea	point(pc),a0			; far away one rectangle is enough for both sides
	movem.w	(a0),d0-d1
	cmp.w	point_before(pc),d0
	ble	.left
	move.w	point_before(pc),d0
.left:
	cmp.w	point_before+2(pc),d1
	bge	.right
	move.w	point_before+2(pc),d1
.right:
	addq.w	#4,d1
	move.w	4(a0),d2
	cmp.w	point_before-point+4(a0),d2
	ble	.top
	move.w	point_before-point+4(a0),d2
.top:
	move.w	ground_now(pc),d3
	addq.w	#1,d3
	bsr	clear_plane
.each_side:
	moveq	#2-1,d6				; left, right
.side:
	move.w	d6,-(sp)
	add.w	d6,d6
	lea	point(pc),a0
	move.w	(a0,d6.w),d2
	move.w	point_before-point(a0,d6.w),d0
	move.w	d2,line_x1
	move.w	d0,line_x0
	cmp.l	#ONE_CLEAR,d7
	bge	.cleared
	cmp.w	d0,d2				; clear all of it the next time
	bge	.in_order
	exg	d0,d2
.in_order:
	move.w	d2,d1
	subq.w	#2,d0
	addq.w	#6,d1
	move.w	4(a0),d2
	cmp.w	point_before-point+4(a0),d2
	ble	.higher
	move.w	point_before-point+4(a0),d2
.higher:
	move.w	ground_now(pc),d3
	addq.w	#1,d3
	bsr	clear_plane
.cleared:
	movem.w	line_x0(pc),d0/d2		; the cable
	move.w	point_before+4(pc),d1
	move.w	point+4(pc),d3
	bsr	draw_line
	cmp.w	posts_from(pc),d7
	bge	.next
	movem.w	line_x0(pc),d0/d2		; the railing
	move.w	point_before+6(pc),d1
	move.w	point+6(pc),d3
	bsr	.thick
	cmp.l	#LOWER_SEEN,d7
	bge	.next
	tst.b	big_things			; (and not on a slow machine)
	beq	.next
	movem.w	line_x0(pc),d0/d2		; and once more, half way down
	move.w	point_before+6(pc),d1
	add.w	ground_before(pc),d1
	asr.w	#1,d1
	move.w	point+6(pc),d3
	add.w	ground_now(pc),d3
	asr.w	#1,d3
	bsr	draw_line
.next:
	move.w	(sp)+,d6
	dbra	d6,.side
	rts
.thick:
	cmp.l	#THICK_NEAR,d7
	bge	draw_line
	tst.b	big_things
	beq	draw_line
	movem.w	d0-d3,-(sp)
	bsr	draw_line
	movem.w	(sp)+,d0-d3
	addq.w	#1,d1
	addq.w	#1,d3
	bra	draw_line

; what stands at the point, at both sides. Changes d0-d6/a0/a2
draw_posts:
	moveq	#2-1,d6
.side:
	move.w	d6,-(sp)
	add.w	d6,d6
	lea	point(pc),a0
	move.w	(a0,d6.w),d0
	move.w	d0,d1
	move.w	scale(pc),d2			; one pixel, three close by
	moveq	#12,d3
	lsr.w	d3,d2
	add.w	d2,d1
	addq.w	#1,d1
	move.w	4(a0),d2
	move.w	ground_now(pc),d3
	moveq	#%100,d4
	bsr	fill_box
	move.w	(sp)+,d6
	dbra	d6,.side
	rts

; a tower, at the point. Changes d0-d6/a0/a2-a3
draw_tower:
	st	over_light
	move.l	bridge_now(pc),a3
	move.l	br_tower(a3),a3
	tst.b	big_things
	bne	.box
	add.w	-2(a3),a3
.box:
	movem.w	(a3)+,d0-d4
	tst.w	d4
	beq	.done
	bsr	world_box
	movem.w	d0-d3,-(sp)
	bsr	clear_box
	movem.w	(sp)+,d0-d3
	bsr	fill_box
	bra	.box
.done:
	movem.l	4(sp),d5-d6
	rts

; as clear_box, but only the plane that lines are in
clear_plane:
	ON_SCREEN
	lea	PLANE_ROW*2(a2),a2
	move.l	a2,(a4)+
	move.w	#SCREEN_ROW,d0
	sub.w	d5,d0
	sub.w	d5,d0
	move.w	d0,(a4)+
	lsl.w	#6,d3
	or.w	d5,d3
	move.w	d3,(a4)+
.none:
	rts

; a line, one pixel wide, in colour 4. in: d0.w, d1.w to d2.w, d3.w: any of it may be outside the screen. a1 = screen. Changes d0-d6/a0/a2
draw_line:
	cmp.w	d0,d2
	bge	.to_the_right
	exg	d0,d2
	exg	d1,d3
.to_the_right:
	tst.w	d2
	bmi	.nothing
	cmp.w	#SCREEN_W-1,d0
	bgt	.nothing
	move.w	d2,d5
	sub.w	d0,d5				; d5 = how wide,
	move.w	d3,d6
	sub.w	d1,d6				; d6 = and how far down
	tst.w	d0
	bpl	.left_in
	muls	d6,d0
	divs	d5,d0
	sub.w	d0,d1
	moveq	#0,d0
.left_in:
	move.w	d2,d4
	sub.w	#SCREEN_W-1,d4
	ble	.right_in
	muls	d6,d4
	divs	d5,d4
	sub.w	d4,d3
	move.w	#SCREEN_W-1,d2
.right_in:
	cmp.w	d1,d3
	bge	.downwards
	exg	d0,d2
	exg	d1,d3
.downwards:
	tst.w	d3
	bmi	.nothing
	cmp.w	#SCREEN_H-1,d1
	bgt	.nothing
	move.w	d2,d5
	sub.w	d0,d5
	move.w	d3,d6
	sub.w	d1,d6
	tst.w	d1
	bpl	.top_in
	muls	d5,d1
	divs	d6,d1
	sub.w	d1,d0
	moveq	#0,d1
.top_in:
	move.w	d3,d4
	sub.w	#SCREEN_H-1,d4
	ble	.bottom_in
	muls	d5,d4
	divs	d6,d4
	sub.w	d4,d2
	move.w	#SCREEN_H-1,d3
.bottom_in:
	sub.w	d0,d2
	sub.w	d1,d3				; (not below 0)
	mulu	#SCREEN_ROW,d1
	lea	ROW_LEFT(a1,d1.l),a2
	move.w	d0,d1
	asr.w	#4,d1
	add.w	d1,d1
	add.w	d1,a2				; a2 = where it starts
	ror.w	#4,d0
	and.w	#$f000,d0
	or.w	#$0bca,d0			; d0 = BLTCON0
	moveq	#1,d4				; d4 = BLTCON1: which way it goes
	tst.w	d2
	bpl	.right
	neg.w	d2
	moveq	#%01001,d4
	cmp.w	d2,d3
	bge	.steep
	moveq	#%10101,d4
	bra	.flat
.right:
	cmp.w	d2,d3
	bge	.steep
	moveq	#%10001,d4
.flat:
	exg	d2,d3
.steep:						; d3 = the longer way, d2 = the shorter
	move.w	d3,d5
	lsl.w	#6,d5
	add.w	#(1<<6)+2,d5			; d5 = BLTSIZE
	add.w	d2,d2
	add.w	d2,d2				; d2 = 4 * the shorter
	add.w	d3,d3
	move.w	d2,d6
	sub.w	d3,d6				; d6 = where it starts to step aside
	bpl	.no_sign
	or.w	#$40,d4
.no_sign:
	add.w	d3,d3
	WAITBLIT
	move.w	d2,BLTBMOD(a6)
	sub.w	d3,d2
	move.w	d2,BLTAMOD(a6)
	move.l	#-1,BLTAFWM(a6)
	move.w	#$8000,BLTADAT(a6)
	move.w	#$ffff,BLTBDAT(a6)
	move.w	#SCREEN_ROW,BLTCMOD(a6)
	move.w	#SCREEN_ROW,BLTDMOD(a6)
	move.w	d4,BLTCON1(a6)
	tst.b	over_light
	beq	.this_plane
	move.w	d0,d1				; in front of a tower: the other two planes lose it
	eor.w	#$ca^$0a,d1
	bsr	.plane
	lea	PLANE_ROW(a2),a2
	bsr	.plane
	lea	PLANE_ROW(a2),a2
	bra	.last_plane
.this_plane:
	lea	PLANE_ROW*2(a2),a2
.last_plane:
	move.w	d0,d1
.plane:
	WAITBLIT
	move.w	d1,BLTCON0(a6)
	move.w	d6,BLTAPTL(a6)
	move.l	a2,BLTCPTH(a6)
	move.l	a2,BLTDPTH(a6)
	move.w	d5,BLTSIZE(a6)
.nothing:
	rts

bridge_on:	dc.w	0
post_space:	dc.l	POST_SPACE
cable_step:	dc.w	2				; bytes in the list of heights
over_left:	dc.w	0
posts_from:	dc.w	0
bridge_z:	dc.l	0				; to its start, negative beyond it
bridge_now:	dc.l	bridges
water_from:	dc.w	0				; rows of road,
water_to:	dc.w	0				; and the first beyond them
point:		dc.w	0,0,0,0				; columns of the left and right railing; lines of the cable and the railings
point_before:	dc.w	0,0,0,0
ground_now:	dc.w	0
ground_before:	dc.w	0
line_x0:	dc.w	0
line_x1:	dc.w	0

; the cable: from the railing up to a tower, down in the middle, and up to the other
cable_long:						; 17 points
	dc.w	46,120,220,340,471,280,150,80,60,80,150,280,471,340,220,120,46
cable_short:						; 13
	dc.w	46,180,361,224,130,76,60,76,130,224,361,180,46
; from, to, bottom, top, planes
	dc.w	tower_red_slow-tower_red
tower_red:
	dc.w	-236,-196,0,480,%111
	dc.w	-236,-224,0,480,%010
	dc.w	196,236,0,480,%111
	dc.w	196,208,0,480,%010
	dc.w	-196,196,216,244,%111
	dc.w	-196,196,208,216,%010
	dc.w	-196,196,330,350,%111
	dc.w	-196,196,440,464,%111
	dc.w	0,0,0,0,0
tower_red_slow:
	dc.w	-236,-196,0,480,%111
	dc.w	196,236,0,480,%111
	dc.w	-196,196,212,244,%111
	dc.w	-196,196,440,464,%111
	dc.w	0,0,0,0,0
	dc.w	tower_white_slow-tower_white
tower_white:
	dc.w	-232,-198,0,390,%100
	dc.w	-232,-222,0,390,%011
	dc.w	198,232,0,390,%100
	dc.w	198,208,0,390,%011
	dc.w	-198,198,214,240,%100
	dc.w	-198,198,206,214,%011
	dc.w	-198,198,366,386,%100
	dc.w	0,0,0,0,0
tower_white_slow:
	dc.w	-232,-198,0,390,%100
	dc.w	198,232,0,390,%100
	dc.w	-198,198,210,240,%100
	dc.w	-198,198,366,386,%100
	dc.w	0,0,0,0,0
	dc.w	tower_stone_slow-tower_stone
tower_stone:
	dc.w	-262,-198,0,390,%011
	dc.w	-262,-242,0,390,%010
	dc.w	198,262,0,390,%011
	dc.w	198,218,0,390,%010
	dc.w	-198,198,290,372,%011
	dc.w	-198,198,276,290,%010
	dc.w	-274,274,372,390,%100
	dc.w	0,0,0,0,0
tower_stone_slow:
	dc.w	-262,-198,0,390,%011
	dc.w	198,262,0,390,%011
	dc.w	-198,198,282,372,%011
	dc.w	-274,274,372,390,%100
	dc.w	0,0,0,0,0
	even
