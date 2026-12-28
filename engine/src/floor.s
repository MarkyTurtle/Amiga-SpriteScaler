; floor.s - the road, drawn by the copper. The checkerboard is in checker.s, and shares the first part of this
;
; The back playfield is a bitmap with two rows for each distance, already in perspective: one for even bands and one for
; odd. The bitmap never changes. On every line the copper picks a row, and which part of it is seen (modulo for the row
; and whole words, BPLCON1 for the rest). Swapping between even and odd by distance makes the ground rush past.
;
; On the flat, line n below the horizon shows row n. For a hill, the ground at line u is moved to line u + hill / u. A
; positive hill gives a brow, with nothing beyond it; a negative one bends the ground up. floor_maps, made on the PC, is
; that turned round: for each line, the u to show.
;
; engine/tests/test_floor.py runs floor_update and follows the copper list line by line.


FAR_COLOURS	equ	16			; bytes of colours for each row

; First the 160 rows are worked out for this camera, into floor_seen: for each,
;	long	BPLCON1 : address in the bitmap
;	long	far rows: where the colours are.  near rows, on a road: colours 0 and 10
; Then every line of the copper list takes the row that floor_maps gives it. Near rows only differ in what alternates on a
; road, grass and tarmac. The other colours are only written on lines that had something else the last time. A road may also have lane
; lines that are not the colour of its white kerbs, or cannot be seen: both are colour 11, one in even bands and one in odd. That
; takes a little longer, so there are two loops.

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

; one near row, with d0, d2 and d4 as in .four. \1 = colours 0 and 10
NEAR_ROW	macro
	move.l	d0,d1
	add.l	d4,d0
	swap	d1
	add.w	d1,d1
	add.w	d1,d1
	move.l	(a3,d1.w),d1			; BPLCON1 : byte offset
	add.w	d2,d1
	move.l	d1,(a0)+
	move.l	\1,(a0)+
	endm
; the same, when it may be in either band
EITHER_ROW	macro
	move.w	(a1)+,d1
	add.w	a4,d1
	move.w	(a1)+,d2
	tst.b	d1
	bmi.s	.odd\@
	NEAR_ROW	a5
	bra.s	.even\@
.odd\@:
	add.w	#FLOOR_ROW*2,d2
	NEAR_ROW	a6
.even\@:
	endm

; one line of floor, \1 lines from a0: the modulo and scroll. d0 = row * 8, a0 = copper, a3 = floor_seen, a5 = -FETCH_BYTES, d3 = the
; address of the row before
LINE_PLACE	macro
	move.l	(a3,d0.w),d1
	move.w	d1,d2
	sub.w	d3,d2
	add.w	a5,d2
	move.w	d2,FIRST_MODULO+(\1)*FLOOR_COPPER(a0)
	move.w	d1,d3
	swap	d1
	move.w	d1,fc_scroll+2+(\1)*FLOOR_COPPER(a0)
	endm
ROAD_LINE	macro
	move.w	(a1)+,d0
	LINE_PLACE	\1
	move.l	4(a3,d0.w),d1
	move.w	d1,fc_colour10+2+(\1)*FLOOR_COPPER(a0)
	swap	d1
	move.w	d1,fc_colour0+2+(\1)*FLOOR_COPPER(a0)
	endm
; the same, with colour 11: d4 in even bands, d5 in odd ones
LANE_LINE	macro
	move.w	(a1)+,d0
	LINE_PLACE	\1
	move.l	4(a3,d0.w),d1
	move.w	d1,fc_colour10+2+(\1)*FLOOR_COPPER(a0)		; ODD_BAND is bit 15. The hardware does not look at it
	bmi.s	.odd\@
	move.w	d4,fc_colour11+2+(\1)*FLOOR_COPPER(a0)
	bra.s	.even\@
.odd\@:
	move.w	d5,fc_colour11+2+(\1)*FLOOR_COPPER(a0)
.even\@:
	swap	d1
	move.w	d1,fc_colour0+2+(\1)*FLOOR_COPPER(a0)
	endm
; \1 = ROAD_LINE or LANE_LINE, for d7 lines, eight at a time. Changes d6-d7
LINES	macro
	moveq	#7,d6
	and.w	d7,d6
	bra.s	.one_more\@
.one\@:
	\1	0
	lea	FLOOR_COPPER(a0),a0
.one_more\@:
	dbra	d6,.one\@
	lsr.w	#3,d7
	bra	.eight_more\@
.eight\@:
	rept	8
	\1	REPTN
	endr
	lea	8*FLOOR_COPPER(a0),a0
.eight_more\@:
	dbra	d7,.eight\@
	endm
ODD_BAND	equ	$8000
; set up every line of a copper list.
; in:	a0 = first FLOOR_COPPER, a1 = floor, a2 = view
; out:	d0.l = address in the bitmap where the first line starts. Changes d0-d7/a0-a5
;	also sets hill_slope, brow_line and brow_z for the objects
floor_update:
	tst.w	fl_road(a1)
	beq	checker_update
	move.l	a6,-(sp)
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

; near rows, four at a time. Both the shift and the bend are straight lines within four rows, to a fraction of a pixel, so
; there is one multiplication for the four; and mostly all four are in the same band
	move.w	(a2),d0				; grass and tarmac in even bands,
	swap	d0
	move.w	4(a2),d0
	move.l	d0,a5
	move.w	8(a2),d0			; and in odd ones
	swap	d0
	move.w	12(a2),d0
	or.w	#ODD_BAND,d0
	move.l	d0,a6
	move.w	(a1),d0
	muls	d3,d0
	move.l	d0,a2				; a2 = bend at the first of the four, 16.16
	moveq	#(FLOOR_ROWS-FAR_ROWS)/4-1,d7
.four:
	move.w	4*4(a1),d1
	muls	d3,d1				; at the first of the next four
	move.l	a2,d4
	sub.l	d1,d4
	asr.l	#2,d4
	add.l	d5,d4				; d4 = shift per row
	move.l	d6,d0
	sub.l	a2,d0				; d0 = bitmap column at the left
	move.l	d1,a2
	move.l	d5,d1
	asl.l	#2,d1
	add.l	d1,d6
	move.w	(a1),d1
	add.w	a4,d1
	move.w	4*3(a1),d2
	add.w	a4,d2
	eor.b	d1,d2				; bit 7 is the band
	bmi	.two_bands
	move.w	2(a1),d2			; d2 = address
	tst.b	d1
	bmi	.odd_band
	rept	4
	NEAR_ROW	a5
	add.w	#FLOOR_ROW*4,d2
	endr
	bra	.next_four
.odd_band:
	add.w	#FLOOR_ROW*2,d2
	rept	4
	NEAR_ROW	a6
	add.w	#FLOOR_ROW*4,d2
	endr
	bra	.next_four
.two_bands:
	rept	4
	EITHER_ROW
	endr
	lea	-4*4(a1),a1
.next_four:
	lea	4*4(a1),a1
	dbra	d7,.four
	ifd	SECOND_ROAD
	tst.w	split_shown			; the road divides: the rows beyond that are somewhere else
	beq.s	.one_road
	bsr	split_rows
.one_road:
	endc
	moveq	#FAR_ROWS,d7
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
	cmp.w	map_here(pc),d0			; the maps have a byte for each line, to save memory. This one is needed as row * 8,
	beq	.same_map			; and mostly it was last time as well
	move.w	d0,map_here
	mulu	#FLOOR_MAP,d0
	add.l	#floor_maps,d0
	move.l	d0,a1
	lea	map_rows(pc),a4
	move.w	(a3),d0				; only from its first line with floor, or a little before
	sub.w	#MAP_FIRST,d0
	bpl.s	.not_first
	moveq	#0,d0
.not_first:
	ext.l	d0
	divu	#10,d0
	moveq	#FLOOR_MAP/10-1,d1
	sub.w	d0,d1
	mulu	#10,d0
	add.w	d0,a1
	add.w	d0,d0
	add.w	d0,a4
.ten:
	rept	10
	moveq	#0,d0
	move.b	(a1)+,d0
	lsl.w	#3,d0
	move.w	d0,(a4)+
	endr
	dbra	d1,.ten
.same_map:
	move.l	#map_rows-MAP_FIRST*2,d0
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
	move.l	d0,a1
	add.w	d2,a1				; a1 = map, from the first line with floor

; the backdrop ends at the horizon, sinks with the brow of a hill, and is hidden behind a climb
	move.w	#HORIZON-FLOOR_FIRST,d6
	cmp.w	d6,d7
	ble.s	.horizon
	move.w	d7,d6
.horizon:
	bsr	backdrop_update			; d3 = address of the row before
	move.w	#-FETCH_BYTES,a5
	move.w	#FLOOR_LINES-1,d5
	sub.w	d7,d5				; d5 = lines of floor - 1

	lea	floor_seen,a3
.far:
	move.w	(a1)+,d0
	cmp.w	a6,d0
	bge.s	.far_done
	LINE_PLACE	0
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
	move.l	4(sp),a2
	move.l	fl_colours(a2),a2
	lea	FAR_ROWS*FAR_COLOURS(a2),a2
	move.w	6(a2),d4
	move.w	14(a2),d5
	ifd	SECOND_ROAD
	tst.w	split_shown
	beq.s	.same_all_along
	bsr	split_lines
	bra	.lines_done
.same_all_along:
	endc
	cmp.w	d4,d5
	bne	.lanes
	LINES	ROAD_LINE
	bra	.lines_done
.lanes:
	LINES	LANE_LINE
.lines_done:

	movem.l	(sp)+,a0-a2
	move.l	fl_gfx(a1),d0			; the first line is always empty
	add.l	#EMPTY_ROW-2,d0
	move.l	(sp)+,a6
	rts

map_rows:	ds.w	FLOOR_MAP		; the hill's map: for each line, row * 8
map_here:	dc.w	-1			; and which one it is
hill_slope:	dc.w	0			; objects at distance z move down by hill_slope * z / 65536 lines
brow_line:	dc.w	0			; and those further away than brow_z
brow_z:		dc.w	0			; are hidden from this line down
