; floor.s - the road and the checkerboard, drawn by the copper
;
; The back playfield is a bitmap with two rows for each distance, already in perspective: one for even bands and one for
; odd. The bitmap never changes. On every line the copper picks a row, and which part of it is seen (modulo for the row
; and whole words, BPLCON1 for the rest). Swapping between even and odd by distance makes the ground rush past.
;
; On the flat at the lowest height, line n below the horizon shows row n. Everything else is a different choice of rows:
;	height	from higher up, line n shows a row further away: n * CAMERA_HEIGHT / height
;	hills	the ground at line u on the flat is moved to line u + hill / u. A positive hill gives a brow, with
;		nothing beyond it; a negative one bends the ground up. floor_maps, made on the PC, is that turned round:
;		for each line, the u to show
;
; engine/tests/test_floor.py runs floor_update and follows the copper list line by line.

; the copper instructions of one line
	rsreset
fc_wait		rs.l	1
fc_scroll	rs.l	1	; BPLCON1
fc_modulo	rs.l	1	; BPL2MOD: from the end of this line to the start of the next
fc_colour0	rs.l	1
fc_colour9	rs.l	1
fc_colour10	rs.l	1
fc_colour11	rs.l	1
FLOOR_COPPER	rs.b	0

FETCH_BYTES	equ	42			; 21 words a line: one extra at the left, for scrolling
EMPTY_ROW	equ	2			; address of the empty row, as in the table of rows
FIRST_MODULO	equ	fc_modulo+2-FLOOR_COPPER

FAR_COLOURS	equ	16			; bytes of colours for each row
; a word after the end of a copper list: how many lines, from the first, may not have the colours of near rows
COLOURS_WRONG	equ	FLOOR_LINES*FLOOR_COPPER+16

; First the 160 rows are worked out for this camera, into floor_seen: for each,
;	long	BPLCON1 : address in the bitmap
;	long	far rows: where the colours are.  near rows, on a road: a word, colour 0
; Then every line of the copper list takes the row that floor_maps gives it. Near rows all have the same colours (but
; for the road's grass), so those are only written on lines that had something else the last time.

; repeat a macro for d7 rows or lines (at least one), eight to a loop. \1 = macro. Changes d0
UNROLL	macro
	move.w	d7,d0
	neg.w	d0
	and.w	#7,d0
	mulu	#(.last\@-.first\@)/8,d0
	addq.w	#7,d7
	lsr.w	#3,d7
	subq.w	#1,d7
	jmp	.first\@(pc,d0.w)
.first\@:
	rept	8
	\1
	endr
.last\@:
	dbra	d7,.first\@
	endm

; one row of road. a0 = floor_seen, a1 = rows, a3 = columns, a4 = camera z, a5 and a6 = grass, d3 = bend,
; d5 = shift per row, d6 = shift. ROAD_START leaves the distance in d0 and the address in d4
ROAD_START	macro
	move.l	(a1)+,d4			; distance : address
	move.l	d4,d0
	swap	d0
	move.w	a4,d1
	add.w	d0,d1
	tst.b	d1				; bit 7 is the band
	bmi.s	.odd\@
	move.w	a5,4(a0)
	bra.s	.even\@
.odd\@:
	add.w	d2,d4
	move.w	a6,4(a0)
.even\@:
	endm
; the bend is in d0. d2 is put back to the size of a row
ROAD_END	macro
	move.l	d6,d1
	add.l	d5,d6
	swap	d1
	sub.w	d0,d1				; bitmap column at the left of the screen
	add.w	d1,d1
	add.w	d1,d1
	move.l	(a3,d1.w),d1			; BPLCON1 : byte offset
	add.w	d4,d1
	move.l	d1,(a0)
	addq.l	#8,a0
	endm
ROAD_ROW	macro
	ROAD_START
	muls	d3,d0
	swap	d0				; bend at this distance
	ROAD_END
	endm

; one row of a floor seen from any height. As above, but a1 = table of rows, d3 = row, d4 = rows per row seen, both 16.16
; \1 = 1 for a far row, which also stores where its colours are (a2 = colours)
ANY_ROW	macro
	move.l	d3,d0
	add.l	d4,d3
	swap	d0
	add.w	d0,d0
	add.w	d0,d0
	move.l	(a1,d0.w),d1			; distance : address
	ifeq	\1-1
	add.w	d0,d0
	add.w	d0,d0
	lea	(a2,d0.w),a5
	move.l	a5,4(a0)
	endc
	move.l	d1,d2
	swap	d2
	add.w	a4,d2
	tst.b	d2
	bpl.s	.even\@
	add.w	a6,d1
.even\@:
	move.l	d6,d0
	add.l	d5,d6
	swap	d0
	add.w	d0,d0
	add.w	d0,d0
	move.l	(a3,d0.w),d0
	add.w	d1,d0
	move.l	d0,(a0)
	addq.l	#8,a0
	endm
ANY_NEAR	macro
	ANY_ROW	0
	endm

; one line of floor: the modulo and scroll. d0 = row * 8, a0 = copper, a3 = floor_seen, a5 = -FETCH_BYTES, d3 = the
; address of the row before
LINE_PLACE	macro
	move.l	(a3,d0.w),d1
	move.w	d1,d2
	sub.w	d3,d2
	add.w	a5,d2
	move.w	d2,FIRST_MODULO(a0)
	move.w	d1,d3
	swap	d1
	move.w	d1,fc_scroll+2(a0)
	endm
ROAD_LINE	macro
	move.w	(a1)+,d0
	LINE_PLACE
	move.w	4(a3,d0.w),fc_colour0+2(a0)
	lea	FLOOR_COPPER(a0),a0
	endm
ANY_LINE	macro
	move.w	(a1)+,d0
	LINE_PLACE
	lea	FLOOR_COPPER(a0),a0
	endm

; set up every line of a copper list.
; in:	a0 = first FLOOR_COPPER, a1 = floor, a2 = view
; out:	d0.l = address in the bitmap where the first line starts. Changes d0-d7/a0-a5
;	also sets hill_slope, brow_line and brow_z for the objects
floor_update:
	move.l	a6,-(sp)
	move.w	FIRST_MODULO(a0),-(sp)		; a modulo is written before the first line, and put back at the end
	movem.l	a0-a2,-(sp)

	move.l	#65536,d0
	divu	vw_height(a2),d0
	move.w	vw_x(a2),d5
	and.w	fl_wrap(a1),d5
	muls	d0,d5				; d5 = sideways shift per row, 16.16
	moveq	#0,d6
	move.w	fl_left(a1),d6
	swap	d6
	move.l	d5,d0
	asr.l	#1,d0
	add.l	d0,d6				; d6 = bitmap column at the left, 16.16, for the middle of row 0
	move.w	vw_z(a2),a4
	lea	floor_seen,a0
	lea	floor_columns-COLUMN_MIN*4,a3
	tst.w	fl_road(a1)
	beq	.any_height

	move.w	vw_bend(a2),d3
	move.l	fl_colours(a1),a2
	move.l	fl_rows(a1),a1
	move.w	#FLOOR_ROW*2,d2
	sub.l	a5,a5				; in place of the grass: from a2 to the colours for this band
	move.w	#8,a6
	moveq	#FAR_ROWS-1,d7
.road_far:
	ROAD_ROW
	moveq	#0,d0
	move.w	-4(a0),d0
	add.l	a2,d0
	move.l	d0,-4(a0)
	lea	FAR_COLOURS(a2),a2
	dbra	d7,.road_far
	move.w	(a2),a5				; grass
	move.w	8(a2),a6
	moveq	#COARSE_ROW-FAR_ROWS,d7
	UNROLL	ROAD_ROW
	moveq	#(FLOOR_ROWS-COARSE_ROW)/4-1,d7
.road_near:
	ROAD_START
	muls	d3,d0
	swap	d0
	move.w	d0,a2
	ROAD_END
	rept	3
	ROAD_START
	move.w	a2,d0
	ROAD_END
	endr
	dbra	d7,.road_near
	moveq	#FAR_ROWS,d7
	bra	.rows_done

.any_height:
	move.l	#CAMERA_HEIGHT*65536/4,d4	; a quarter, so that the division fits; put back below
	divu	vw_height(a2),d4
	and.l	#$ffff,d4
	lsl.l	#2,d4				; d4 = bitmap rows per row seen, 16.16
	move.l	d4,d3
	lsr.l	#1,d3				; d3 = bitmap row
	move.w	vw_height(a2),d7		; far rows: until bitmap row FAR_ROWS
	mulu	#FAR_ROWS,d7
	divu	#CAMERA_HEIGHT,d7
	addq.w	#1,d7
	move.w	d7,-(sp)
	subq.w	#1,d7
	move.l	fl_colours(a1),a2
	move.w	#FLOOR_ROW,a6
	move.l	fl_rows(a1),a1
.any_far:
	ANY_ROW	1
	dbra	d7,.any_far
	move.w	#FLOOR_ROWS,d7
	sub.w	(sp),d7
	UNROLL	ANY_NEAR
	move.w	(sp)+,d7
.rows_done:
	lsl.w	#3,d7
	move.w	d7,a6				; a6 = where the near rows start in floor_seen

; the hill: which map, how much sky, and what the objects need to know
	movem.l	(sp),a0-a2
	move.w	vw_hill(a2),d0
	sub.w	#HILL_MIN,d0
	bpl.s	.not_low
	moveq	#0,d0
.not_low:
	cmp.w	#HILL_MAX-HILL_MIN,d0
	ble.s	.not_high
	move.w	#HILL_MAX-HILL_MIN,d0
.not_high:
	lsr.w	#4,d0				; d0 = map number
	move.w	d0,d1
	lsl.w	#4,d1
	add.w	#HILL_MIN,d1
	ext.l	d1
	lsl.l	#8,d1
	divs	vw_height(a2),d1
	move.w	d1,hill_slope
	move.w	d0,d1
	add.w	d1,d1
	add.w	d1,d1
	lea	floor_brows,a3
	add.w	d1,a3				; two words for each hill: first line of floor, distance of the brow
	move.w	2(a3),d2
	mulu	vw_height(a2),d2
	lsr.l	#4,d2
	bne.s	.brow
	move.w	#$7fff,d2			; no brow
.brow:
	move.w	d2,brow_z
	mulu	#FLOOR_MAP*2,d0
	add.l	#floor_maps,d0
	move.w	#MAX_HORIZON,d1
	sub.w	vw_horizon(a2),d1		; d1 = where in the map the first copper line is
	move.w	(a3),d7
	sub.w	d1,d7				; d7 = lines of sky
	move.w	d7,d2
	add.w	#FLOOR_FIRST,d2
	move.w	d2,brow_line
	move.w	d1,d2
	add.w	d7,d2
	add.w	d2,d2
	move.w	fl_road(a1),d6
	move.l	d0,a1
	add.w	d2,a1				; a1 = map, from the first line with floor

	lea	sky_colours,a4
	move.w	#-FETCH_BYTES,a5
	moveq	#0,d3				; d3 = address of the row before
	move.w	#FLOOR_LINES-1,d5
	sub.w	d7,d5				; d5 = lines of floor - 1
	subq.w	#1,d7
	bmi.s	.sky_done
.sky:
	moveq	#EMPTY_ROW,d2
	sub.w	d3,d2
	add.w	a5,d2
	move.w	d2,FIRST_MODULO(a0)
	moveq	#EMPTY_ROW,d3
	move.w	(a4)+,fc_colour0+2(a0)
	lea	FLOOR_COPPER(a0),a0
	dbra	d7,.sky
.sky_done:

	lea	floor_seen,a3
.far:
	move.w	(a1)+,d0
	cmp.w	a6,d0
	bge.s	.far_done
	LINE_PLACE
	move.l	4(a3,d0.w),a2
	move.w	(a2)+,fc_colour0+2(a0)
	move.w	(a2)+,fc_colour9+2(a0)
	move.w	(a2)+,fc_colour10+2(a0)
	move.w	(a2)+,fc_colour11+2(a0)
	lea	FLOOR_COPPER(a0),a0
	dbra	d5,.far
.far_done:
	subq.l	#2,a1
	addq.w	#1,d5				; d5 = lines still to do. The map always leaves some

; put the near colours back on lines that were sky or far last time
	move.l	(sp),a4
	move.w	#FLOOR_LINES,d0
	sub.w	d5,d0
	move.w	COLOURS_WRONG(a4),d1
	move.w	d0,COLOURS_WRONG(a4)
	sub.w	d0,d1
	ble.s	.colours_right
	move.l	4(sp),a2
	move.l	fl_colours(a2),a2
	lea	FAR_ROWS*FAR_COLOURS(a2),a2
	move.l	a0,a4
	subq.w	#1,d1
.put_back:
	move.w	(a2),fc_colour0+2(a4)
	move.w	2(a2),fc_colour9+2(a4)
	move.w	4(a2),fc_colour10+2(a4)
	move.w	6(a2),fc_colour11+2(a4)
	lea	FLOOR_COPPER(a4),a4
	dbra	d1,.put_back
.colours_right:

	move.w	d5,d7
	tst.w	d6
	beq	.any_lines
	UNROLL	ROAD_LINE
	bra	.lines_done
.any_lines:
	UNROLL	ANY_LINE
.lines_done:

	movem.l	(sp)+,a0-a2
	moveq	#0,d0				; the first line's address, from the modulo that led to it
	move.w	FIRST_MODULO(a0),d0
	add.w	#FETCH_BYTES-2,d0		; 2: the extra word at the left
	add.l	fl_gfx(a1),d0
	move.w	(sp)+,FIRST_MODULO(a0)
	move.l	(sp)+,a6
	rts

hill_slope:	dc.w	0			; objects at distance z move down by hill_slope * z / 65536 lines
brow_line:	dc.w	0			; and those further away than brow_z
brow_z:		dc.w	0			; are hidden from this line down
