; checker.s - the checkerboard: like the road in floor.s, but flat and straight, and seen from any height
;
; From twice as high up, a line shows the row that was at half its distance below the horizon. So the row to show goes up by
; the same amount from each line to the next, and so does the shift to the side.
;
; The bitmap has strips of light and dark that run to the horizon. Each band of distance has its own two shades (8 pairs, then
; they repeat), which makes the checks. As the camera moves, each band moves down the screen, so only the lines it has just
; reached need new colours. BAND_LINES remembers where they were in this list.
;
; A game can change the colours at any time, by changing fl_colours: for another stage, one of checker_stages.

BAND_LENGTH	equ	1<<FLOOR_BAND_BIT

; one line. d3 = row, d4 = rows per line, d5 = shift per line, d6 = shift, all 16.16. a0 = copper, a1 = rows, a3 = columns,
; a4 = address of the line before, a5 = -FETCH_BYTES. \1 = 1 for a far line, which also gets its colours: a2 = colours,
; a6 = camera z
CHECKER_ROW	macro
	move.l	d3,d0
	add.l	d4,d3
	swap	d0
	add.w	d0,d0
	add.w	d0,d0
	move.w	2(a1,d0.w),d1			; address
	ifeq	\1-1
	move.w	(a1,d0.w),d2			; distance
	add.w	a6,d2
	lsr.w	#FLOOR_BAND_BIT-2,d2
	and.w	#7*4,d2				; band
	lsl.w	#3,d0
	add.w	d0,d2
	move.l	(a2,d2.w),d2
	move.w	d2,fc_colour11+2(a0)
	swap	d2
	move.w	d2,fc_colour0+2(a0)
	endc
	move.l	d6,d0
	add.l	d5,d6
	swap	d0
	add.w	d0,d0
	add.w	d0,d0
	move.l	(a3,d0.w),d0			; BPLCON1 : byte offset
	add.w	d0,d1
	move.w	d1,d2
	sub.w	a4,d2
	move.w	d1,a4
	add.w	a5,d2
	move.w	d2,FIRST_MODULO(a0)
	swap	d0
	move.w	d0,fc_scroll+2(a0)
	lea	FLOOR_COPPER(a0),a0
	endm
CHECKER_NEAR	macro
	CHECKER_ROW	0
	endm

; as floor_update
checker_update:
	move.l	a6,-(sp)
	movem.l	a0-a2,-(sp)

	clr.w	hill_slope
	move.w	#$7fff,brow_z

	move.w	vw_horizon(a2),d7
	sub.w	#FLOOR_FIRST,d7			; lines before the floor
	move.w	d7,d6				; the backdrop ends there too
	bsr	backdrop_update
	move.w	d3,-(sp)			; address of the row before the floor

	move.l	#65536,d0
	divu	vw_height(a2),d0
	move.w	vw_x(a2),d5
	and.w	fl_wrap(a1),d5
	mulu	d0,d5				; d5 = sideways shift per line, 16.16
	moveq	#0,d6
	move.w	fl_left(a1),d6
	swap	d6
	move.l	d5,d0
	lsr.l	#1,d0
	add.l	d0,d6				; d6 = bitmap column at the left, for the middle of the first line
	move.l	#CAMERA_HEIGHT*65536/4,d4	; a quarter, so that the division fits; put back below
	divu	vw_height(a2),d4
	and.l	#$ffff,d4
	lsl.l	#2,d4				; d4 = bitmap rows per line, 16.16
	move.l	d4,d3
	lsr.l	#1,d3				; d3 = bitmap row
	move.w	vw_height(a2),d7		; far lines: until bitmap row FAR_ROWS
	mulu	#FAR_ROWS,d7
	divu	#CAMERA_HEIGHT,d7
	addq.w	#1,d7
	move.w	(sp),a4				; a4 = address of the line before
	move.w	d7,(sp)				; (the number of far lines, in its place)
	subq.w	#1,d7
	move.w	vw_z(a2),a6
	move.l	fl_colours(a1),a2
	move.l	fl_rows(a1),a1
	lea	floor_columns-COLUMN_MIN*4,a3
	move.w	#-FETCH_BYTES,a5
.far:
	CHECKER_ROW	1
	dbra	d7,.far

	move.l	10(sp),a2			; the view again. (a0 and a4 are where the far lines ended)
	move.w	#SCREEN_H,d7
	sub.w	vw_horizon(a2),d7
	sub.w	(sp),d7				; d7 = near lines
	move.w	#FLOOR_LINES,d0
	sub.w	d7,d0
	move.w	d0,-(sp)			; first near line of the list
	UNROLL	CHECKER_NEAR

; the bands of the near lines, from the bottom of the screen up
	movem.l	4(sp),a0-a2
	lea	bands_now,a3
	moveq	#16-1,d0
.empty:
	clr.l	(a3)+
	dbra	d0,.empty
	move.w	vw_height(a2),d5
	ext.l	d5
	lsl.l	#8,d5				; d5 = height * 256: divided by a distance, gives the line below the horizon
	move.w	#SCREEN_H,d1
	sub.w	vw_horizon(a2),d1
	move.l	d5,d6
	divu	d1,d6				; d6 = distance at the bottom of the screen
	add.w	vw_z(a2),d6
	and.w	#-BAND_LENGTH,d6		; d6 = where its band starts, counted along the ground
	move.w	vw_horizon(a2),d4
	sub.w	#FLOOR_FIRST,d4			; d4 = the horizon as a line of the list
	move.w	#FLOOR_LINES,d7			; d7 = line after the last of this band
	move.l	fl_colours(a1),a5
	cmp.l	FLOOR_COLOURS(a0),a5
	beq.s	.same_colours
	move.l	a5,FLOOR_COLOURS(a0)
	move.w	#FLOOR_LINES,sky_before		; (for the edges, below)
	lea	BAND_LINES(a0),a3		; other colours: no line has the right ones
	moveq	#16-1,d0
.forget:
	clr.l	(a3)+
	dbra	d0,.forget
.same_colours:
	lea	FAR_ROWS*8*4(a5),a5		; near colours
.band:
	move.w	d6,d0
	add.w	#BAND_LENGTH,d0
	sub.w	vw_z(a2),d0			; d0 = distance of the band's far side
	moveq	#0,d3
	move.w	d0,d3
	lsr.w	#1,d3
	add.l	d5,d3
	divu	d0,d3
	add.w	d4,d3				; d3 = its first line
	cmp.w	(sp),d3
	bge.s	.not_past
	move.w	(sp),d3
.not_past:
	move.w	d6,d0
	lsr.w	#FLOOR_BAND_BIT-2,d0
	moveq	#7*4,d1
	and.w	d0,d1
	move.l	(a5,d1.w),d2			; its colours
	and.w	#15*4,d0
	lea	bands_now,a3
	move.w	d3,(a3,d0.w)
	move.w	d7,2(a3,d0.w)
	lea	BAND_LINES(a0),a3
	add.w	d0,a3				; where it was in this list. Already coloured there
	move.w	d3,d0				; the lines it has now above that
	move.w	d7,d1
	cmp.w	(a3),d1
	ble.s	.above
	move.w	(a3),d1
.above:
	bsr.s	.colour
	move.w	d3,d0				; and below
	move.w	d7,d1
	cmp.w	2(a3),d0
	bge.s	.below
	move.w	2(a3),d0
.below:
	bsr.s	.colour
	move.w	d3,d7
	add.w	#BAND_LENGTH,d6
	cmp.w	(sp),d3
	bgt.s	.band

	lea	bands_now,a3
	lea	BAND_LINES(a0),a4
	moveq	#16-1,d0
.keep:
	move.l	(a3)+,(a4)+
	dbra	d0,.keep

; the two bitplanes show neighbouring rows, so where the edge of a strip moves by a pixel from one to the next, that pixel is
; colour 9 or 10. Make both the shade half way: it softens the edges. Only on lines that were not floor, or had other colours
	move.w	SKY_LINES(a0),d0
	move.w	sky_before(pc),d1
	sub.w	d0,d1
	ble.s	.edges_done
	move.l	fl_colours(a1),a5
	move.w	(FAR_ROWS+3)*8*4(a5),d2
	mulu	#FLOOR_COPPER,d0
	lea	(a0,d0.w),a4
	subq.w	#1,d1
.edge:
	move.w	d2,fc_colour9+2(a4)
	move.w	d2,fc_colour10+2(a4)
	lea	FLOOR_COPPER(a4),a4
	dbra	d1,.edge
.edges_done:

	addq.l	#4,sp
	movem.l	(sp)+,a0-a2
	move.l	fl_gfx(a1),d0			; the first line is always empty
	add.l	#EMPTY_ROW-2,d0
	move.l	(sp)+,a6
	rts

; colour lines d0 to d1 - 1 of the list a0 with d2. Changes d0-d1/a4
.colour:
	sub.w	d0,d1
	ble.s	.none
	mulu	#FLOOR_COPPER,d0
	lea	(a0,d0.w),a4
	subq.w	#1,d1
	swap	d2
.colour_line:
	move.w	d2,fc_colour0+2(a4)
	swap	d2
	move.w	d2,fc_colour11+2(a4)
	swap	d2
	lea	FLOOR_COPPER(a4),a4
	dbra	d1,.colour_line
	swap	d2
.none:
	rts
