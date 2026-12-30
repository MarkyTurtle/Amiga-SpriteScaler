; backdrop.s - mountains and clouds on the horizon, behind everything
;
; The floor's two bitplanes are not needed above the horizon, so the backdrop goes there: a strip BACKDROP_LINES high, at the
; start of the floor's bitmap. It has three colours of its own, which can be different on every line, and it can slide
; sideways. No blits, and little for the CPU: while the horizon stays where it is, only the sideways position changes.
;
; Above the strip the copper list shows the empty row that follows it in the bitmap. There is always at least one such line.

FETCH_BYTES	equ	42			; 21 words a line: one extra at the left, for scrolling
BACKDROP_ROW	equ	FLOOR_ROW*FLOOR_PLANES
EMPTY_ROW	equ	BACKDROP_LINES*BACKDROP_ROW+2	; address of the empty row, as in the table of rows

; set up the lines of a copper list above the floor.
; in:	a0 = first FLOOR_COPPER, a2 = view
;	d7.w = lines before the floor, d6.w = the line of the list after the backdrop's last, not less than that
; out:	a0 = the floor's first line, d3.w = address of the row before it. d6-d7/a1-a2 are not changed
;	sky_before = lines before the floor the last time this list was set up
; Changes d0-d5/a3-a5
backdrop_update:
	move.w	SKY_LINES(a0),d4
	move.w	d4,sky_before
	move.w	d7,SKY_LINES(a0)
	move.w	d6,d5
	sub.w	#BACKDROP_LINES,d5		; d5 = the backdrop's first line, at least 1

; the sky's own colour, on lines that were floor
	move.w	d7,d1
	sub.w	d4,d1
	ble.s	.sky_done
	move.w	d4,d0
	mulu	#FLOOR_COPPER,d0
	lea	(a0,d0.w),a4
	move.l	sky_table,a3
	add.w	d4,a3
	add.w	d4,a3
	subq.w	#1,d1
.sky:
	move.w	(a3)+,fc_colour0+2(a4)
	lea	FLOOR_COPPER(a4),a4
	dbra	d1,.sky
.sky_done:

	moveq	#0,d3
	move.w	vw_pan(a2),d3
	and.w	#BACKDROP_WRAP-1,d3
	addq.w	#1,d3
	add.w	d3,d3
	add.w	d3,d3
	lea	floor_columns-COLUMN_MIN*4,a3
	move.l	(a3,d3.w),d3			; d3 = BPLCON1 : byte offset
	move.l	d3,d2
	swap	d2				; d2 = BPLCON1

; is it where it was in this list, with no more of it showing?
	move.w	BACKDROP_SHIFT(a0),a5
	move.w	d2,BACKDROP_SHIFT(a0)
	move.w	BACKDROP_AT(a0),d0
	move.w	d5,BACKDROP_AT(a0)
	cmp.w	d5,d0
	bne.s	.moved
	cmp.w	d4,d7
	bgt.s	.moved
	move.w	d5,d1
	mulu	#FLOOR_COPPER,d1
	add.w	d1,a0
	move.w	d3,d1
	FETCH_HERE 1
	sub.w	#EMPTY_ROW+FETCH_BYTES,d1
	move.w	d1,FIRST_MODULO(a0)		; from the empty row to the top of the backdrop
	move.w	d7,d0
	sub.w	d5,d0
	cmp.w	d2,a5
	beq.s	.still
	subq.w	#1,d0
.slide:
	move.w	d2,fc_scroll+2(a0)
	lea	FLOOR_COPPER(a0),a0
	dbra	d0,.slide
	bra.s	.done
.still:
	mulu	#FLOOR_COPPER,d0
	add.w	d0,a0
	bra.s	.done

; no: empty lines first, from the first that was not empty before
.moved:
	cmp.w	d4,d0
	ble.s	.least
	move.w	d4,d0
.least:
	cmp.w	d5,d0
	ble.s	.least_2
	move.w	d5,d0
.least_2:
	tst.w	d0
	bgt.s	.not_first
	moveq	#1,d0				; nothing leads to the very first line
.not_first:
	move.w	d0,d1
	mulu	#FLOOR_COPPER,d1
	add.w	d1,a0
	move.w	d5,d1
	sub.w	d0,d1
	bra.s	.empty_next
.empty:
	FETCH_HERE -1
	move.w	#-FETCH_BYTES,FIRST_MODULO(a0)
	lea	FLOOR_COPPER(a0),a0
.empty_next:
	dbra	d1,.empty

	move.l	backdrop_table,a4
	move.w	d3,d1
	FETCH_HERE 1
	sub.w	#EMPTY_ROW+FETCH_BYTES,d1
	move.w	d7,d0
	sub.w	d5,d0
	subq.w	#1,d0
.line:
	move.w	d1,FIRST_MODULO(a0)
	FETCH_HERE -1
	move.w	#BACKDROP_ROW-FETCH_BYTES,d1
	move.w	d2,fc_scroll+2(a0)
	move.w	(a4)+,fc_colour9+2(a0)
	move.w	(a4)+,fc_colour10+2(a0)
	move.w	(a4)+,fc_colour11+2(a0)
	lea	FLOOR_COPPER(a0),a0
	dbra	d0,.line

.done:
	move.w	d7,d0
	sub.w	d5,d0
	subq.w	#1,d0
	mulu	#BACKDROP_ROW,d0
	add.w	d0,d3				; address of the last line that shows
	rts

sky_before:	dc.w	0
; colours a game can change: then it must call colours_changed
sky_table:	dc.l	sky_colours			; for each line from FLOOR_FIRST that can be sky
backdrop_table:	dc.l	backdrop_colours		; for each line of the backdrop, colours 9, 10 and 11
