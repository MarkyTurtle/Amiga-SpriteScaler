; objects.s - moving, depth sorting, and turning positions into ladder entries

; list the objects in the order they are stored, and remember where they are. Changes d0/a0-a2
init_objects:
	lea	objects,a0
	lea	draw_order,a1
	lea	object_starts,a2
	moveq	#OBJECTS-1,d0
.object:
	move.l	a0,(a1)+
	move.w	ob_z(a0),(a2)+
	lea	OBJECT(a0),a0
	dbra	d0,.object
	rts

; put the objects back at the distances they started at. Changes d0/a0-a1
reset_objects:
	lea	objects,a0
	lea	object_starts,a1
	moveq	#OBJECTS-1,d0
.object:
	move.w	(a1)+,ob_z(a0)
	lea	OBJECT(a0),a0
	dbra	d0,.object
	rts

; how many of them there are. A game with OBJECTS_VARY can do without the last ones: objects_used says how many it has. out: \1.w = objects - \2
COUNT_OBJECTS	macro
	ifd	OBJECTS_VARY
	move.w	objects_used,\1
	subq.w	#\2,\1
	else
	moveq	#OBJECTS-\2,\1
	endc
	endm

; move everything towards the camera; what passes it goes to the back. Changes d0-d3/a0
move_objects:
	move.w	distance,d0
	lea	objects+ob_z,a0
	moveq	#OBJECT,d3
	COUNT_OBJECTS	d2,1
.object:
	move.w	(a0),d1
	sub.w	d0,d1
	cmp.w	#Z_GONE,d1
	blt.s	.passed
.in_front:
	move.w	d1,(a0)
	add.w	d3,a0
	dbra	d2,.object
	rts
.passed:
	add.w	#Z_FAR-Z_GONE,d1
	bra.s	.in_front

; order draw_order far to near. The order hardly changes between frames, which suits an insertion sort: mostly this just goes
; through the list once. Changes d0-d3/a0-a4
sort_objects:
	lea	draw_order,a0
	move.l	(a0)+,a2
	move.w	ob_z(a2),d1			; d1 = distance of the one before
	COUNT_OBJECTS	d3,2
.next:
	move.l	(a0)+,a2
	move.w	ob_z(a2),d0
	cmp.w	d1,d0
	bgt.s	.nearer_before
	move.w	d0,d1
	dbra	d3,.next
	rts
.nearer_before:
	lea	-4(a0),a1			; a1 = slot to fill
	lea	draw_order,a4
.shift:
	move.l	-(a1),a3
	cmp.w	ob_z(a3),d0
	ble.s	.place				; the one before is further away: in order
	move.l	a3,4(a1)
	cmp.l	a4,a1
	bne.s	.shift
	move.l	a2,(a1)
	dbra	d3,.next			; d1 is still that of the last in the list
	rts
.place:
	move.l	a2,4(a1)
	dbra	d3,.next
	rts

; draw them all, far to near.
; in: a1 = screen buffer, a4 = its clear list, a6 = CUSTOM
; out: d0.w = images drawn. Changes everything but a6
draw_objects:
	move.l	a1,-(sp)
	move.l	a4,-(sp)
	lea	draw_order,a5
	COUNT_OBJECTS	d0,1
.object:
	move.l	(a5)+,a1
	move.l	ob_ladder(a1),d1
	beq	.nothing
	move.w	ob_z(a1),d2
	cmp.w	view_far,d2
	bgt	.nothing
	move.w	d0,-(sp)
	move.l	d1,a0
	sub.w	#Z_GONE,d2
	lsr.w	#Z_SHIFT,d2
	add.w	d2,d2
	cmp.w	#(Z_NEAR-Z_GONE)>>(Z_SHIFT-1),d2
	bge.s	.not_close
	move.w	le_closer(a0),d1		; nearer than Z_NEAR: some images have larger sizes for that
	beq.s	.not_close
	lea	close_table,a2
	move.w	(a2,d2.w),d3
	cmp.w	d1,d3
	ble.s	.closer
	move.w	d1,d3
.closer:
	sub.w	d3,a0
.not_close:
	add.w	d2,d2
	lea	depth_table,a2
	add.w	(a2,d2.w),a0			; a0 = ladder entry for this distance
	move.w	2(a2,d2.w),d2			; d2 = 16384 * Z_NEAR / z

	move.w	ob_x(a1),d0
	sub.w	camera_x,d0
	muls	d2,d0
	lsl.l	#2,d0
	swap	d0				; d0 = x * Z_NEAR / z
	move.l	game_floor,a2
	tst.w	fl_road(a2)
	beq.s	.straight
	move.w	ob_z(a1),d1			; follow the road
	muls	bend,d1
	swap	d1
	add.w	d1,d0
.straight:
	add.w	centre_x,d0
	sub.w	le_hotx(a0),d0
	move.w	camera_height,d1
	sub.w	ob_y(a1),d1
	muls	d2,d1
	lsl.l	#2,d1
	swap	d1
	add.w	horizon,d1
	move.w	ob_z(a1),d2
	move.w	#SCREEN_H,clip_bottom
	cmp.w	brow_z,d2
	ble.s	.this_side
	move.w	brow_line,clip_bottom		; beyond the brow of a hill, which hides its lower part
.this_side:
	move.w	hill_slope,d3
	beq.s	.flat
	muls	d3,d2
	swap	d2
	add.w	d2,d1
.flat:
	sub.w	le_hoty(a0),d1

	bsr	cull_test
	bne.s	.hidden
	move.l	6(sp),a1
	tst.w	le_words(a0)
	bne.s	.one_image
	move.l	-4(a5),a2			; made of several: compose.s
	bsr	draw_parts
	bra.s	.hidden
.one_image:
	tst.w	le_tiled(a0)
	beq.s	.as_it_is
	tst.b	tiles_on
	beq.s	.as_it_is
	move.l	-4(a5),a2
	move.w	ob_z(a2),d2
	sub.w	#Z_GONE,d2
	lsr.w	#Z_SHIFT,d2
	add.w	d2,d2
	add.w	d2,d2
	lea	depth_table,a2
	move.w	2(a2,d2.w),d2
	bsr	draw_tiled
	bra.s	.hidden
.as_it_is:
	bsr	draw_image
.hidden:
	move.w	(sp)+,d0
.nothing:
	dbra	d0,.object

	move.w	#SCREEN_H,clip_bottom
	lea	overlays,a5
	moveq	#OVERLAYS-1,d0
.overlay:
	move.w	d0,-(sp)
	move.l	(a5)+,d2
	movem.w	(a5)+,d0-d1
	tst.l	d2
	beq.s	.none
	move.l	d2,a0
	sub.w	le_hotx(a0),d0
	sub.w	le_hoty(a0),d1
	move.l	6(sp),a1
	bsr	draw_image
.none:
	move.w	(sp)+,d0
	dbra	d0,.overlay

	clr.l	(a4)				; end the clear list
	clr.l	4(a4)
	move.l	a4,d0
	sub.l	(sp)+,d0
	divu	#CLEAR_ENTRY,d0
	addq.l	#4,sp
	rts
