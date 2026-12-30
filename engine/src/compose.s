; compose.s - large things built from a few small images, each used many times
;
; Such a thing has a LADDER_ENTRY for each size, as an image has, so an object can be either. But le_words is 0, and le_image is the address of a list of parts, the same for all sizes:
;	cl_ header, then for each part where its middle is at Z_NEAR, in pixels from the object's position, and how many bytes further on than this entry its own LADDER_ENTRY is.
;
; Images come in steps, but the places do not: they are worked out here for the exact distance. Each block's image is the next size up from what it should be, never a smaller one, and is drawn around the block's
; middle. So neighbours always overlap, a little more or a little less, and when a block changes its size its edge moves a pixel or two under or over the next one, while the whole
; grows as smoothly as the road.
;
; Or it is one picture, cut into a few pieces to save memory: what has no holes needs no mask. Then the pieces have to fit exactly, and all grow in steps together. le_height is then the scale for its size.
;
; A gateway also has depth: the inner sides of its legs, and what is over the road from below, open up as one goes through. They are three plain rectangles from the front's edges to where the edges of the back
; are, DEPTH further away, with lines in another colour for the courses. A second set of blocks would look much the same, and takes five times as long to draw.
;
; Nearer than Z_NEAR images do not grow any more. Something over the road goes on opening up all the same. What is across the road rises, and stays as closely packed as it is: a block that leaves the
; screen at one side comes in at the other. What stands beside the road moves apart.

	rsreset
cl_parts	rs.w	1			; how many there are, less 1
cl_across	rs.w	1			; how many of them, from the first, are across the road. Below 0: it does not stand over the road, and does not come nearer than Z_NEAR
cl_wide		rs.w	1			; how wide those are together: at least the screen and one of them
cl_back		rs.w	1			; how many bytes further on what is known of its back is, or 0
CL_HEADER	rs.b	0

	rsreset
bk_leg		rs.w	1			; how far from the middle of the road the middle of a leg is
bk_half		rs.w	1			; half of its width
bk_beam		rs.w	1			; how high the middle of what is over the road is, * -1
bk_under	rs.w	1			; half of its height, or 0 if it has holes: then there is nothing to see from below
bk_left		rs.b	2			; colours: the leg at the left, and its lines
bk_right	rs.b	2
bk_below	rs.b	2

SCALE_ONE	equ	13			; bits after the point in part_scale. It can be 4 at most
DEPTH		equ	44
DEPTH_SEEN	equ	1100				; further away than this it is a pixel or two
COURSES		equ	14				; from line to line

; in: d0.w, d1.w = the object's place on the screen, a0 = LADDER_ENTRY, a1 = screen buffer, a2 = OBJECT, a4 = clear list. out: a4 moved on. Changes d0-d7/a1-a3
draw_parts:
	move.l	a5,-(sp)
	move.l	a1,part_screen
	move.l	a0,part_of
	move.l	le_image(a0),a5
	move.w	le_height(a0),d4
	bne	.in_steps
	move.w	ob_z(a2),d3
	move.l	#Z_NEAR<<SCALE_ONE,d4
	divu	d3,d4				; d4 = exact scale

	sub.w	#Z_GONE,d3			; the object's place is only right to a few units of distance. For something so large that shows
	lsr.w	#Z_SHIFT,d3
	add.w	d3,d3
	add.w	d3,d3
	lea	depth_table,a3
	move.w	d4,d5
	add.w	d5,d5
	sub.w	2(a3,d3.w),d5			; d5 = by how much its scale is wrong, * 16384
	move.w	ob_x(a2),d2
	sub.w	camera_x,d2
	muls	d5,d2
	lsl.l	#2,d2
	swap	d2
	add.w	d2,d0
	move.w	camera_height,d2
	sub.w	ob_y(a2),d2
	muls	d5,d2
	lsl.l	#2,d2
	swap	d2
	add.w	d2,d1
.in_steps:
	move.w	d0,part_x
	move.w	d1,part_y
	tst.w	cl_back(a5)
	beq.s	.flat
	cmp.w	#DEPTH_SEEN,ob_z(a2)
	bge.s	.flat
	bsr	draw_depth
.flat:
	bsr	draw_list
	move.l	(sp)+,a5
	rts

; in: a5 = list, a2 = OBJECT, d4.w = scale, part_x, part_y and part_screen, a4 = clear list. Changes d0-d3/d5-d7/a0-a1/a3, and a4 moves on
draw_depth:
	movem.l	d4/a2/a5,-(sp)
	move.w	d4,front_scale
	add.w	cl_back(a5),a5
	lea	front_left(pc),a3
	move.w	part_x(pc),d0
	move.w	part_y(pc),d1
	bsr	.edges

	move.w	#DEPTH,d3			; the same for the back: everything about it is worked out for its own distance
	add.w	ob_z(a2),d3
	move.l	#Z_NEAR<<SCALE_ONE,d4
	divu	d3,d4
	move.w	ob_x(a2),d0
	sub.w	camera_x,d0
	muls	d4,d0
	lsl.l	#16-SCALE_ONE,d0
	swap	d0
	move.w	d3,d1
	muls	bend,d1
	swap	d1
	add.w	d1,d0
	add.w	centre_x,d0
	move.w	camera_height,d1
	sub.w	ob_y(a2),d1
	muls	d4,d1
	lsl.l	#16-SCALE_ONE,d1
	swap	d1
	muls	hill_slope,d3
	swap	d3
	add.w	d3,d1
	add.w	horizon,d1
	move.w	d1,back_ground
	bsr	.edges				; (a3 = back_left)
	mulu	#COURSES,d4
	moveq	#SCALE_ONE,d0
	lsr.l	d0,d4
	move.w	d4,course

; from below
	movem.w	front_left(pc),d0-d2/d4-d6	; left, right and lower edge, of the front and of the back
	move.w	d6,d3
	tst.w	bk_under(a5)
	beq.s	.no_under
	move.w	d2,d1
	subq.w	#1,d1
	movem.w	front_left(pc),d0/d2
	and.w	#-16,d0				; its ends are behind the legs
	add.w	#15,d2
	and.w	#-16,d2
	cmp.w	#1<<(SCALE_ONE-1),front_scale
	bgt.s	.wide_legs
	movem.w	front_left(pc),d0/d2
.wide_legs:
	move.w	bk_below(a5),d7
	clr.w	-(sp)				; without lines
	bsr	.fill
	addq.l	#2,sp
.no_under:
	move.w	course(pc),-(sp)
	movem.w	front_left(pc),d0-d2/d4		; the leg at the left: from its front edge to its back edge
	subq.w	#3,d0
	move.w	d2,d1
	move.w	d4,d2
	move.w	back_ground(pc),d3
	move.w	bk_left(a5),d7
	bsr	.fill
	movem.w	front_right(pc),d1/d4-d6	; and at the right
	move.w	d6,d0
	move.w	d1,d2
	addq.w	#3,d2
	move.w	d4,d1
	move.w	back_ground(pc),d3
	move.w	bk_right(a5),d7
	bsr	.fill
	addq.l	#2,sp
	movem.l	(sp)+,d4/a2/a5
	rts

; in: d0.w, d1.w = place, d4.w = scale, a3 = three words for the inner edges of the legs and the lower edge of what is over the road. a3 moves on. Changes d2/d5-d7
.edges:
	move.w	d4,d5				; images do not grow beyond Z_NEAR
	cmp.w	#1<<SCALE_ONE,d5
	ble.s	.grows
	move.w	#1<<SCALE_ONE,d5
.grows:
	move.w	bk_leg(a5),d6
	muls	d4,d6
	move.w	bk_half(a5),d7
	muls	d5,d7
	sub.l	d7,d6
	lsl.l	#16-SCALE_ONE,d6
	swap	d6
	move.w	d0,d2
	sub.w	d6,d2
	move.w	d2,(a3)+
	add.w	d0,d6
	move.w	d6,(a3)+
	move.w	bk_beam(a5),d6
	muls	d4,d6
	muls	bk_under(a5),d5
	add.l	d5,d6
	lsl.l	#16-SCALE_ONE,d6
	swap	d6
	add.w	d1,d6
	move.w	d6,(a3)+
	rts

; in: d0.w, d1.w = left and top, d2.w, d3.w = right and bottom, not included, d7.w = colour : colour of the lines, 4(sp) = lines from one to the next. Changes d0-d7/a0-a3
.fill:
	tst.w	d0
	bpl.s	.left_done
	moveq	#0,d0
.left_done:
	cmp.w	#SCREEN_W,d2
	ble.s	.right_done
	move.w	#SCREEN_W,d2
.right_done:
	tst.w	d1
	bpl.s	.top_done
	moveq	#0,d1
.top_done:
	cmp.w	clip_bottom,d3
	ble.s	.bottom_done
	move.w	clip_bottom,d3
.bottom_done:
	move.w	d3,d6
	sub.w	d1,d6				; d6 = height
	ble	.nothing
	cmp.w	d0,d2
	ble	.nothing
	subq.w	#1,d2
	move.w	d1,a3				; a3 = top
	mulu	#SCREEN_ROW,d1
	move.l	part_screen(pc),a1
	add.l	d1,a1
	moveq	#15,d3
	and.w	d0,d3
	moveq	#-1,d4
	lsr.w	d3,d4				; d4 = first word mask
	moveq	#15,d3
	and.w	d2,d3
	add.w	d3,d3
	lea	to_here(pc),a0
	move.w	(a0,d3.w),d5			; d5 = last word mask
	lsr.w	#4,d0
	lsr.w	#4,d2
	sub.w	d0,d2
	addq.w	#1,d2				; d2 = words
	add.w	d0,d0
	lea	ROW_LEFT(a1,d0.w),a1	; a1 = where it is
	move.w	d2,d0
	add.w	d0,d0
	neg.w	d0
	add.w	#PLANE_ROW,d0
	move.l	a1,(a4)+			; to be cleared: every plane of every line
	move.w	d0,(a4)+
	move.w	d6,d1
	mulu	#PLANES*64,d1
	add.w	d2,d1
	move.w	d1,(a4)+
	add.w	#SCREEN_ROW-PLANE_ROW,d0	; d0 = modulo for one plane
	move.w	d6,d3
	lsl.w	#6,d3
	or.w	d2,d3				; d3 = BLTSIZE
	WAITBLIT
	clr.w	BLTCON1(a6)
	move.w	#$ffff,BLTADAT(a6)
	move.w	d4,BLTAFWM(a6)
	move.w	d5,BLTALWM(a6)
	and.w	d4,d5				; d5 = -1: nothing to keep in its words
	move.w	d0,BLTCMOD(a6)
	move.w	d0,BLTDMOD(a6)
	move.l	a1,a0
	move.w	d7,d4
	lsr.w	#8,d4
	bset	#PLANES,d4			; (a bit that says when all are done)
.plane:
	move.l	#$01ff03fa,d1			; ones,
	lsr.w	#1,d4
	bcs.s	.ones
	move.l	#$0100030a,d1			; or zeros
.ones:
	cmp.w	#-1,d5
	bne.s	.keep
	swap	d1				; whole words only: nothing has to be read, which takes half the time
.keep:
	WAITBLIT
	move.w	d1,BLTCON0(a6)
	move.l	a0,BLTCPTH(a6)
	move.l	a0,BLTDPTH(a6)
	move.w	d3,BLTSIZE(a6)
	lea	PLANE_ROW(a0),a0
	cmp.w	#1,d4
	bne.s	.plane

; the courses, counted from the ground up. Only the planes in which they are different
	move.w	4(sp),d5
	cmp.w	#4,d5
	blt	.nothing
	move.w	d7,d4
	lsr.w	#8,d4
	eor.b	d7,d4				; d4 = planes that change
	beq	.nothing
	moveq	#0,d1
	move.w	back_ground(pc),d1
	sub.w	a3,d1				; lines from the top to the ground
	ble	.nothing
	divu	d5,d1
	swap	d1				; d1 = the first of them
	sub.w	d1,d6
	ble	.nothing
	mulu	#SCREEN_ROW,d1
	add.l	d1,a1
	subq.w	#1,d6
	ext.l	d6
	divu	d5,d6
	addq.w	#1,d6				; how many
	lsl.w	#6,d6
	or.w	d2,d6
	subq.w	#1,d5
	mulu	#SCREEN_ROW,d5
	add.w	d5,d0
	WAITBLIT
	move.w	d0,BLTCMOD(a6)
	move.w	d0,BLTDMOD(a6)
.course_plane:
	lsr.b	#1,d4
	bcc.s	.next_plane
	move.w	#$03fa,d1
	btst	#0,d7
	bne.s	.line_ones
	move.w	#$030a,d1
.line_ones:
	WAITBLIT
	move.w	d1,BLTCON0(a6)
	move.l	a1,BLTCPTH(a6)
	move.l	a1,BLTDPTH(a6)
	move.w	d6,BLTSIZE(a6)
.next_plane:
	lsr.b	#1,d7
	lea	PLANE_ROW(a1),a1
	tst.b	d4
	bne.s	.course_plane
.nothing:
	rts
front_left:	dc.w	0				; the inner edges of the legs, and the lower edge of what is over the road
front_right:	dc.w	0,0
back_left:	dc.w	0,0,0
back_ground:	dc.w	0
course:		dc.w	0
front_scale:	dc.w	0

; in: a5 = list, d4.w = scale, and part_x, part_y, part_of and part_screen. Changes d0-d7/a0-a3/a5
draw_list:
	move.w	(a5)+,d7			; (cl_parts)
	move.w	(a5)+,d2			; (cl_across)
	move.w	(a5)+,part_wide
	addq.l	#2,a5				; (cl_back)
	clr.w	part_near
	cmp.w	#1<<SCALE_ONE,d4
	ble.s	.scale_known
	tst.w	d2
	bpl.s	.over_us
	move.w	#1<<SCALE_ONE,d4
	bra.s	.scale_known
.over_us:
	move.w	d2,part_near			; how many are still to come that are across,
	st	part_close
	bra.s	.known
.scale_known:
	sf	part_close
.known:
	move.w	d4,part_scale
.part:
	move.w	(a5)+,d0
	move.w	(a5)+,d1
	move.l	part_of(pc),a0
	add.w	(a5)+,a0
	move.w	part_scale(pc),d2
	tst.b	part_close
	beq.s	.both
	subq.w	#1,part_near
	bmi.s	.beside
	muls	d2,d1				; across the road, and near: only up
	lsl.l	#16-SCALE_ONE,d1
	swap	d1
	add.w	part_x(pc),d0
	move.w	le_hotx(a0),d2
	neg.w	d2
.too_left:
	cmp.w	d2,d0
	bgt.s	.not_left
	add.w	part_wide(pc),d0
	bra.s	.too_left
.not_left:
	neg.w	d2
	add.w	#SCREEN_W,d2
.too_right:
	cmp.w	d2,d0
	blt.s	.placed
	sub.w	part_wide(pc),d0
	bra.s	.too_right
.both:
	muls	d2,d1
	lsl.l	#16-SCALE_ONE,d1
	swap	d1
.beside:
	muls	d2,d0
	lsl.l	#16-SCALE_ONE,d0
	swap	d0
	add.w	part_x(pc),d0
.placed:
	add.w	part_y(pc),d1
	sub.w	le_hoty(a0),d1
	sub.w	le_hotx(a0),d0
	cmp.w	#SCREEN_W,d0			; most of a near one is off the screen
	bge.s	.off
	move.w	d0,d2
	add.w	le_width(a0),d2
	ble.s	.off
	move.l	part_screen(pc),a1
	move.w	d7,-(sp)
	bsr	draw_image
	move.w	(sp)+,d7
.off:
	dbra	d7,.part
	rts
part_x:		dc.w	0
part_y:		dc.w	0
part_scale:	dc.w	0				; Z_NEAR / z
part_wide:	dc.w	0
part_near:	dc.w	0
part_close:	dc.b	0				; nearer than Z_NEAR, and over the road
	even
part_screen:	dc.l	0
part_of:	dc.l	0
