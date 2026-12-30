; floor.s - the road, drawn by the copper. The checkerboard is in checker.s, and shares the first part of this
;
; The back playfield is a bitmap with two rows for each distance, already in perspective: one for even bands and one for
; odd. The bitmap never changes. On every line the copper picks a row, and which part of it is seen (modulo for the row
; and whole words, BPLCON1 for the rest). Swapping between even and odd by distance makes the ground rush past.
;
; On the flat, line n below the horizon shows row n. For a hill, the ground at line u is moved to line u + hill / u. A
; positive hill gives a brow, with nothing beyond it; a negative one bends the ground up. floor_counts, made on the PC, says
; for each hill how many lines show each row: mostly 1, but none of some, and 2 or more of others. For near rows it says so for four at a time. There are so many hills that the horizon moves
; by no more than a line or so from one to the next.
;
; So the rows are gone through once, far to near, and each is written straight to its lines. Each has colours of its own as long as it is in the haze (FAR_ROWS). After that they only
; differ in what alternates on a road, grass and tarmac, and the other colours are only written on lines that had something else the last time. A road may also have lane
; lines that are not the colour of its white kerbs, or cannot be seen: both are colour 11, one in even bands and one in odd.
; Near rows go four at a time: mostly all four are in the same band, and on one line each.
;
; Where the road divides (split_shown, in the racer's fork.s) the rows beyond the fork have a bend and a shift of their own, and there are lane lines on some only. So the rows are done
; in three parts: as far as there are lane lines beyond the fork, the rest beyond it, and those before it. The road is always flat there.
;
; engine/tests/test_floor.py runs floor_update and follows the copper list line by line.


FAR_COLOURS	equ	16			; bytes of colours for each row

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

; four near rows, a line each. d0 = bitmap column, d4 = shift per row, d2 = how much further on the next row is than the end of a line, a3 = columns, d3 as in .four
FOUR_PLACES	macro
	rept	4
	move.l	d0,d1
	add.l	d4,d0
	swap	d1
	add.w	d1,d1
	add.w	d1,d1
	move.l	(a3,d1.w),d1			; BPLCON1 : byte offset
	move.w	d1,d7
	sub.w	d3,d7
	move.w	d7,FIRST_MODULO+REPTN*FLOOR_COPPER(a0)
	move.w	d1,d3
	sub.w	d2,d3
	swap	d1
	move.w	d1,fc_scroll+2+REPTN*FLOOR_COPPER(a0)
	endr
	endm
; and their colours. \1 = grass and tarmac, \2 = lane lines
FOUR_COLOURS	macro
	move.l	\1,d1
	rept	4
	move.w	d1,fc_colour10+2+REPTN*FLOOR_COPPER(a0)
	endr
	swap	d1
	rept	4
	move.w	d1,fc_colour0+2+REPTN*FLOOR_COPPER(a0)
	endr
	move.w	lanes_differ(pc),d1
	beq.s	.no_lanes\@
	move.w	\2(pc),d1
	rept	4
	move.w	d1,fc_colour11+2+REPTN*FLOOR_COPPER(a0)
	endr
.no_lanes\@:
	endm

; one far row, on as many lines as show it. d6 counts from FAR_LEFT. \1: could the road have gone out of sight to the side? Then, as in FAR_COLUMN, it stays there; with one comparison
FAR_ROW	macro
	move.w	(a1)+,d0			; distance
	move.w	d0,d2
	muls	d4,d0
	swap	d0				; d0 = bend there
	move.l	d6,d1
	add.l	d5,d6
	swap	d1
	sub.w	d0,d1				; bitmap column at the left of the screen, from FAR_LEFT on
	ifne	\1
	cmp.w	#FAR_RIGHT-FAR_LEFT,d1
	bhi.s	.far_aside
.far_column:
	endc
	add.w	d1,d1
	add.w	d1,d1
	move.l	(a3,d1.w),d1			; BPLCON1 : byte offset
	add.w	(a1)+,d1			; address
	move.l	a5,a6
	add.w	a4,d2
	tst.b	d2				; bit 7 is the band
	bpl.s	.far_even\@
	add.w	#FAR_ODD,d1
	addq.l	#8,a6
.far_even\@:
	lea	FAR_COLOURS(a5),a5
	move.b	(a2)+,d0
	beq.s	.far_unseen\@
.far_line\@:
	move.w	d1,d2
	sub.w	d3,d2
	move.w	d2,FIRST_MODULO(a0)
	move.w	d1,d3
	FETCH_HERE 1
	add.w	#FETCH_BYTES,d3
	swap	d1
	move.w	d1,fc_scroll+2(a0)
	move.w	(a6)+,fc_colour0+2(a0)
	move.w	(a6)+,fc_colour9+2(a0)
	move.w	(a6)+,fc_colour10+2(a0)
	move.w	(a6)+,fc_colour11+2(a0)
	lea	FLOOR_COPPER(a0),a0
	subq.b	#1,d0
	beq.s	.far_unseen\@
	swap	d1				; another line of the same
	subq.l	#8,a6
	bra.s	.far_line\@
.far_unseen\@:
	endm

; set up every line of a copper list.
; in:	a0 = first FLOOR_COPPER, a1 = floor, a2 = view
; out:	d0.l = address in the bitmap where the first line starts. Changes d0-d7/a0-a5
;	also sets hill_slope, brow_line and brow_z for the objects
floor_update:
	tst.w	fl_road(a1)
	ifnd	NO_CHECKER
	beq	checker_update
	endc
	move.l	a6,-(sp)
	movem.l	a0-a2,-(sp)

; the hill: which map, how much sky, and what the objects need to know
	move.w	vw_hill(a2),d0
	sub.w	#HILL_MIN,d0
	bpl.s	.not_low
	moveq	#0,d0
.not_low:
	cmp.w	#HILL_MAX-HILL_MIN,d0
	ble.s	.not_high
	move.w	#HILL_MAX-HILL_MIN,d0
.not_high:
	add.w	#HILL_STEP/2,d0			; the nearest
	lsr.w	#2,d0				; (HILL_STEP)
	lea	hill_numbers,a3
	move.b	(a3,d0.w),d1
	moveq	#0,d0
	move.b	d1,d0				; d0 = map number
	ifd	SECOND_ROAD
	tst.w	split_shown
	beq.s	.as_it_is
	move.w	#FLAT_HILL,d0
.as_it_is:
	endc
	move.w	d0,d1
	add.w	d1,d1
	lea	floor_hills,a3
	move.w	(a3,d1.w),d1
	ext.l	d1
	lsl.l	#8,d1
	divs	vw_height(a2),d1
	move.w	d1,hill_slope
	move.w	d0,d1
	lsl.w	#3,d1
	lea	floor_brows,a3
	add.w	d1,a3				; four words for each hill: first line of floor, distance of the brow, first row, first line of the near ones
	move.w	2(a3),d2
	mulu	vw_height(a2),d2
	lsr.l	#4,d2
	bne.s	.brow
	move.w	#$7fff,d2			; no brow
.brow:
	move.w	d2,brow_z
	mulu	#FLOOR_COUNTS,d0
	add.l	#floor_counts,d0
	move.l	d0,counts_at
	move.w	4(a3),first_row
	move.w	#MAX_HORIZON,d1
	sub.w	vw_horizon(a2),d1		; d1 = where in the map the first copper line is
	move.w	(a3),d7
	sub.w	d1,d7				; d7 = lines of sky
	move.w	d7,d2
	add.w	#FLOOR_FIRST,d2
	move.w	d2,brow_line
	move.w	6(a3),d2
	sub.w	d1,d2
	move.w	d2,near_line

; the backdrop ends at the horizon, sinks with the brow of a hill, and is hidden behind a climb
	move.w	#HORIZON-FLOOR_FIRST,d6
	cmp.w	d6,d7
	ble.s	.horizon
	move.w	d7,d6
.horizon:
	bsr	backdrop_update			; d3 = address of the row before

; put the near colours back on lines that were sky or far last time
	move.l	(sp),a4				; the list
	move.l	4(sp),a2
	move.l	fl_colours(a2),a2
	lea	FAR_ROWS*FAR_COLOURS(a2),a2
	move.w	near_line(pc),d0
	move.w	COLOURS_WRONG(a4),d1
	move.w	d0,COLOURS_WRONG(a4)
	ifd	PANEL_LINE
	move.w	d1,d2
	sub.w	#PANEL_LINE-FLOOR_FIRST+1,d2	; from that line on the game has another use for the move to colour 9, which is always the same there
	endc
	sub.w	d0,d1
	ble.s	.colours_right
	mulu	#FLOOR_COPPER,d0
	add.w	d0,a4
	subq.w	#1,d1
.put_back:
	move.w	(a2),fc_colour0+2(a4)
	ifd	PANEL_LINE
	cmp.w	d2,d1
	ble.s	.not_colour9
	endc
	move.w	2(a2),fc_colour9+2(a4)
.not_colour9:
	move.w	4(a2),fc_colour10+2(a4)
	move.w	6(a2),fc_colour11+2(a4)
	lea	FLOOR_COPPER(a4),a4
	dbra	d1,.put_back
.colours_right:
	movem.l	4(sp),a1-a2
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
	lea	floor_columns-COLUMN_MIN*4,a3
	move.w	vw_bend(a2),d4
	move.w	d4,bend_now
	move.l	fl_colours(a1),a5
	move.l	fl_rows(a1),a1
	ifd	SECOND_ROAD
	move.l	a5,palette_road
	tst.w	split_shown
	beq.s	.undivided
	bsr	split_start			; the bend and the shift beyond the fork
	move.w	d4,bend_now
.undivided:
	endc
	move.l	counts_at(pc),a2
	move.w	first_row(pc),d7		; beyond the brow, or too far away
	add.w	d7,a2
	move.w	d7,d0
	add.w	d0,d0
	add.w	d0,d0
	add.w	d0,a1
	add.w	d0,d0
	add.w	d0,d0
	add.w	d0,a5
	moveq	#FAR_ROWS-1,d0
	sub.w	d7,d0
	bra.s	.next_hidden
.hidden:
	add.l	d5,d6
.next_hidden:
	dbra	d7,.hidden
	move.w	d0,d7
	FETCH_HERE 1
	add.w	#FETCH_BYTES,d3			; d3 = where the hardware is after the line before

	sub.l	#FAR_LEFT<<16,d6
	add.w	#FAR_LEFT*4,a3
	ifd	SECOND_ROAD
	tst.w	split_shown
	bne	.divided
	endc
	sub.w	#FAR_ROWS-FAR_SAFE,d7		; d7 = rows that need a look, less 1
	bmi.s	.all_safe
.far_row:
	FAR_ROW	1
	dbra	d7,.far_row
	moveq	#FAR_ROWS-FAR_SAFE-1,d7
	bra.s	.safe_row
.far_aside:
	spl	d1				; (0 or -1: too far to the left, or to the right)
	ext.w	d1
	and.w	#FAR_RIGHT-FAR_LEFT,d1
	bra.s	.far_column
.all_safe:
	add.w	#FAR_ROWS-FAR_SAFE,d7
.safe_row:
	FAR_ROW	0
	dbra	d7,.safe_row
.far_done:
	add.l	#FAR_LEFT<<16,d6
	sub.w	#FAR_LEFT*4,a3

; near rows. Both the shift and the bend are straight lines within four rows, to a fraction of a pixel, so there is one multiplication for the four.
; d3 counts from the address of the first of the four, in the even band
	move.w	(a5),grass_even
	move.w	8(a5),grass_odd
	move.w	6(a5),lane_even
	move.w	14(a5),lane_odd
	move.w	6(a5),d0
	sub.w	14(a5),d0
	move.w	d0,lanes_differ
	move.w	(a5),d0
	swap	d0
	move.w	4(a5),d0
	move.w	8(a5),d1
	swap	d1
	move.w	12(a5),d1
	move.l	d0,a5				; a5 = grass and tarmac in even bands,
	move.l	d1,a6				; a6 = and in odd ones
	sub.w	2(a1),d3
	moveq	#(FLOOR_ROWS-FAR_ROWS)/4-1,d0
	move.w	d0,-(sp)			; 4(sp) = groups left
	move.w	(a1),d0
	muls	d4,d0
	move.l	d0,-(sp)			; (sp) = bend at the first of the four, 16.16
	FETCH_HERE -1
	move.w	#FLOOR_ROW*4-FETCH_BYTES,d2
	ifd	SECOND_ROAD
	tst.w	split_shown
	bne	.near_parts
	endc
.four:
	move.w	4*4(a1),d1
	muls	bend_now(pc),d1			; at the first of the next four
	move.l	(sp),d4
	move.l	d6,d0
	sub.l	d4,d0				; d0 = bitmap column at the left, 16.16
	move.l	d1,(sp)
	sub.l	d1,d4
	asr.l	#2,d4
	add.l	d5,d4				; d4 = shift per row
	move.l	d5,d1
	asl.l	#2,d1
	add.l	d1,d6
	tst.b	(a2)+				; one line each?
	bne	.one_by_one
	move.w	(a1),d1
	add.w	a4,d1
	move.w	4*3(a1),d7
	add.w	a4,d7
	eor.b	d1,d7				; and all in one band?
	bmi	.one_by_one
	lea	4*4(a1),a1
	tst.b	d1
	bmi	.odd_band
	FOUR_PLACES
	FOUR_COLOURS	a5,lane_even
	bra	.next_four
.odd_band:
	sub.w	#FLOOR_ROW*2,d3
	FOUR_PLACES
	add.w	#FLOOR_ROW*2,d3
	FOUR_COLOURS	a6,lane_odd
.next_four:
	lea	4*FLOOR_COPPER(a0),a0
	subq.w	#1,4(sp)
	bpl	.four
	bra	.rows_done

.one_by_one:
	move.l	a2,-(sp)
	moveq	#0,d1
	move.b	-(a2),d1
	add.w	d1,d1
	add.w	d1,d1
	lea	floor_groups,a2
	add.w	d1,a2
	rept	4
	move.w	(a1)+,d7
	addq.l	#2,a1
	add.w	a4,d7
	move.l	d0,d1
	add.l	d4,d0
	swap	d1
	add.w	d1,d1
	add.w	d1,d1
	move.l	(a3,d1.w),d1
	ifne	REPTN
	add.w	#REPTN*FLOOR_ROW*4,d1
	endc
	move.b	(a2)+,d2
	beq.s	*+6				; (over the next, which is 4 bytes)
	bsr.w	.these_lines
	endr
	sub.w	#4*FLOOR_ROW*4,d3
	move.l	(sp)+,a2
	FETCH_HERE -1
	move.w	#FLOOR_ROW*4-FETCH_BYTES,d2
	subq.w	#1,4(sp)
	bpl	.four
	bra	.rows_done
; one near row, on d2.b lines. d1 = place, d7 = distance
.these_lines:
	tst.b	d7
	bmi.s	.odd_lines
.even_line:
	sub.w	d1,d3
	neg.w	d3
	move.w	d3,FIRST_MODULO(a0)
	move.w	d1,d3
	FETCH_HERE 1
	add.w	#FETCH_BYTES,d3
	swap	d1
	move.w	d1,fc_scroll+2(a0)
	swap	d1
	move.w	grass_even(pc),fc_colour0+2(a0)
	move.w	a5,fc_colour10+2(a0)
	move.w	lane_even(pc),fc_colour11+2(a0)
	lea	FLOOR_COPPER(a0),a0
	subq.b	#1,d2
	bne.s	.even_line
	rts
.odd_lines:
	add.w	#FLOOR_ROW*2,d1
.odd_line:
	sub.w	d1,d3
	neg.w	d3
	move.w	d3,FIRST_MODULO(a0)
	move.w	d1,d3
	FETCH_HERE 1
	add.w	#FETCH_BYTES,d3
	swap	d1
	move.w	d1,fc_scroll+2(a0)
	swap	d1
	move.w	grass_odd(pc),fc_colour0+2(a0)
	move.w	a6,fc_colour10+2(a0)
	move.w	lane_odd(pc),fc_colour11+2(a0)
	lea	FLOOR_COPPER(a0),a0
	subq.b	#1,d2
	bne.s	.odd_line
	rts

.rows_done:
	ifd	SECOND_ROAD
	tst.w	parts_left
	bne	.next_part
	endc
	addq.l	#6,sp
	movem.l	(sp)+,a0-a2
	move.l	fl_gfx(a1),d0			; the first line is always empty
	add.l	#EMPTY_ROW-2,d0
	move.l	(sp)+,a6
	rts

	ifd	SECOND_ROAD
; the far rows of a road that divides, in up to three parts
.divided:
	move.w	first_row(pc),row_now
	move.w	lanes_row,d7
	bsr	far_part			; with lane lines, on the roads beyond the fork
	add.l	#colours_no_lanes,a5
	sub.l	palette_road(pc),a5
	move.w	fork_row,d7
	bsr	far_part			; without
	add.l	palette_road(pc),a5
	sub.l	#colours_no_lanes,a5
	cmp.w	#FAR_ROWS,fork_row
	bge.s	.all_beyond
	move.w	row_now(pc),d0
	bsr	split_end
	move.w	d4,bend_now
.all_beyond:
	moveq	#FAR_ROWS,d7
	bsr	far_part			; and the one before it
	bra	.far_done

; and the near ones: four rows at a time, so the lane lines end up to two lines from where they should. (sp) and 4(sp) as in .four
.near_parts:
	move.w	#FAR_ROWS-2,d1
	move.w	lanes_row,d0
	sub.w	d1,d0
	bpl.s	.some_lanes
	moveq	#0,d0
.some_lanes:
	lsr.w	#2,d0				; d0 = groups to there,
	move.w	fork_row,d7
	sub.w	d1,d7
	bpl.s	.some_beyond
	moveq	#0,d7
.some_beyond:
	lsr.w	#2,d7				; and to the fork
	moveq	#(FLOOR_ROWS-FAR_ROWS)/4,d1
	cmp.w	d1,d0
	ble.s	.lanes_end
	move.w	d1,d0
.lanes_end:
	cmp.w	d1,d7
	ble.s	.fork_seen
	move.w	d1,d7
.fork_seen:
	sub.w	d7,d1
	move.w	d1,part_groups+0
	sub.w	d0,d7
	move.w	d7,part_groups+2
	move.w	d0,part_groups+4
	move.w	#3,parts_left
	st	lanes_differ
.next_part:
	move.w	parts_left(pc),d0
	beq	.rows_done
	subq.w	#1,d0
	move.w	d0,parts_left
	beq.s	.before_fork
	subq.w	#1,d0
	bne.s	.lanes_right
	move.w	lane_even(pc),lane_even_kept
	move.w	a5,lane_even			; tarmac. (In odd bands colour 11 is the kerbs', and there are no lane lines)
	bra.s	.lanes_right
.before_fork:
	move.w	lane_even_kept(pc),lane_even
	cmp.w	#FAR_ROWS,fork_row
	blt.s	.lanes_right			; (that was in the far rows)
	moveq	#(FLOOR_ROWS-FAR_ROWS)/4,d0
	sub.w	part_groups+0(pc),d0
	add.w	d0,d0
	add.w	d0,d0
	add.w	#FAR_ROWS,d0
	move.w	bend_now(pc),d4
	bsr	split_end
	move.w	d4,bend_now
	muls	(a1),d4
	move.l	d4,(sp)
.lanes_right:
	move.w	parts_left(pc),d0
	add.w	d0,d0
	move.w	part_groups(pc,d0.w),d0
	subq.w	#1,d0
	bmi	.next_part
	move.w	d0,4(sp)
	bra	.four
part_groups:	dc.w	0,0,0				; how many are in each part, the last first
	endc

counts_at:	dc.l	0				; the hill's: for each row, how many lines show it
first_row:	dc.w	0				; the first that any line shows,
near_line:	dc.w	0				; and the first line of the list with a near one
bend_now:	dc.w	0
grass_even:	dc.w	0
grass_odd:	dc.w	0
lane_even:	dc.w	0
lane_odd:	dc.w	0
lanes_differ:	dc.w	0
	ifd	SECOND_ROAD
parts_left:	dc.w	0
lane_even_kept:	dc.w	0
row_now:	dc.w	0
palette_road:	dc.l	0

; the far rows from row_now to before d7, if there are any. The rest as for FAR_ROW
far_part:
	cmp.w	#FAR_ROWS,d7
	ble.s	.not_near
	moveq	#FAR_ROWS,d7
.not_near:
	sub.w	row_now(pc),d7
	ble.s	.none
	add.w	d7,row_now
	subq.w	#1,d7
.far_row:
	FAR_ROW	1
	dbra	d7,.far_row
.none:
	rts
.far_aside:
	spl	d1
	ext.w	d1
	and.w	#FAR_RIGHT-FAR_LEFT,d1
	bra.s	.far_column
	endc

hill_slope:	dc.w	0			; objects at distance z move down by hill_slope * z / 65536 lines
brow_line:	dc.w	0			; and those further away than brow_z
brow_z:		dc.w	0			; are hidden from this line down
