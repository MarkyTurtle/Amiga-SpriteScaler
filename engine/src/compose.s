; compose.s - large things built from a few small images, each used many times
;
; Such a thing has a LADDER_ENTRY for each size, as an image has, so an object can be either. But le_words is 0, and le_image is the address of a list of parts, the same for all sizes:
;	cl_ header, then for each part where its middle is at Z_NEAR, in pixels from the object's position, and how many bytes further on than this entry its own LADDER_ENTRY is.
;
; Images come in steps, but the places do not: they are worked out here for the exact distance. Each block's image is the next size up from what it should be, never a smaller one, and is drawn around the block's
; middle. So neighbours always overlap, a little more or a little less, and when a block changes its size its edge moves a pixel or two under or over the next one, while the whole
; grows as smoothly as the road.
;
; Nearer than Z_NEAR images do not grow any more. Something over the road goes on opening up all the same. What is across the road rises, and stays as closely packed as it is: a block that leaves the
; screen at one side comes in at the other. What stands beside the road moves apart.

	rsreset
cl_parts	rs.w	1			; how many there are, less 1
cl_across	rs.w	1			; how many of them, from the first, are across the road. Below 0: it does not stand over the road, and does not come nearer than Z_NEAR
cl_wide		rs.w	1			; how wide those are together: at least the screen and one of them
CL_HEADER	rs.b	0

SCALE_ONE	equ	13			; bits after the point in part_scale. It can be 4 at most

; in: d0.w, d1.w = the object's place on the screen, a0 = LADDER_ENTRY, a1 = screen buffer, a2 = OBJECT, a4 = clear list. out: a4 moved on. Changes d0-d7/a1-a3
draw_parts:
	move.l	a5,-(sp)
	move.l	a1,part_screen
	move.l	a0,part_of
	move.l	le_image(a0),a5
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
	move.w	d0,part_x
	move.w	camera_height,d2
	sub.w	ob_y(a2),d2
	muls	d5,d2
	lsl.l	#2,d2
	swap	d2
	add.w	d2,d1
	move.w	d1,part_y

	move.w	(a5)+,d7			; (cl_parts)
	move.w	(a5)+,d2			; (cl_across)
	move.w	(a5)+,part_wide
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
	move.l	(sp)+,a5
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
