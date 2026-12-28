; compose.s - large things built from a few small images, each used many times
;
; Such a thing has a LADDER_ENTRY for each size, as an image has, so an object can be either. But le_words is 0, and le_image is the address of a list of parts:
;	cl_ headers, then for each part its place from the object's position, in pixels, and how many bytes further on than this entry its own LADDER_ENTRY is.
; The places are worked out for every size on the PC, together with the sizes of the parts, so that they always touch.
;
; Something over the road goes on moving apart when it is nearer than Z_NEAR, where images do not grow any more. Then only its last parts are drawn, those that reach down to the
; ground, further and further to the sides. The others are above the screen by then.

	rsreset
cl_parts	rs.w	1			; how many there are, less 1
cl_near		rs.w	1			; nearer than Z_NEAR: how many, less 1. Below 0: draw it as an image, all of it
cl_skip		rs.w	1			; and the bytes to the first of them
CL_HEADER	rs.b	0

; in: d0.w, d1.w = the object's place on the screen, a0 = LADDER_ENTRY, a1 = screen buffer, a2 = OBJECT, a4 = clear list. out: a4 moved on. Changes d0-d7/a1-a3
draw_parts:
	move.l	a5,-(sp)
	move.w	d0,part_x
	move.w	d1,part_y
	move.l	a1,part_screen
	move.l	a0,part_of
	move.l	le_image(a0),a5
	move.w	(a5)+,d7			; (cl_parts)
	clr.w	part_spread
	move.w	(a5)+,d1
	move.w	(a5)+,d2
	tst.w	d1
	bmi.s	.whole
	cmp.w	#Z_NEAR,ob_z(a2)
	bge.s	.whole
	move.w	d1,d7
	add.w	d2,a5
	move.l	#Z_NEAR<<8,d0
	divu	ob_z(a2),d0
	move.w	d0,part_spread
.whole:
.part:
	move.w	(a5)+,d0
	move.w	part_spread(pc),d1
	beq.s	.not_apart
	muls	d1,d0
	asr.l	#8,d0
.not_apart:
	add.w	part_x(pc),d0
	move.w	(a5)+,d1
	add.w	part_y(pc),d1
	move.l	part_of(pc),a0
	add.w	(a5)+,a0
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
part_spread:	dc.w	0				; Z_NEAR / z, * 256, or 0
part_screen:	dc.l	0
part_of:	dc.l	0
