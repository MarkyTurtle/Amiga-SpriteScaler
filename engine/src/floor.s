; floor.s - the road and the checkerboard, drawn by the copper
;
; The back playfield is a bitmap with one row for every screen line below the horizon, already in perspective. The
; bitmap never changes. On every line the copper picks which part of the row is seen (modulo for whole words, BPLCON1
; for the rest) and sets the colours: swapping them by distance is what makes the ground rush past.
;
; The four colours are the background (0) and 9 to 11. Colour 10 is the same in every band, so its copper moves are
; written once, by build_copper.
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
LINE_BYTES	equ	FLOOR_ROW*FLOOR_PLANES

; set up every line of a copper list for the camera's position.
; in:	a0 = first FLOOR_COPPER, a1 = floor
;	d3.w = bend, d4.w = camera z, d5.w = camera x
; out:	d0.l = address in the bitmap where the first line starts. Changes d0-d7/a0-a5
; The middle of a line at distance z moves right by bend * z / 65536 pixels, as do objects at that distance
floor_update:
	move.w	fc_modulo+2-FLOOR_COPPER(a0),-(sp)	; the loop writes one modulo before the first line
	move.l	a0,-(sp)
	move.l	a1,-(sp)
	tst.w	fl_bends(a1)
	bne.s	.bends
	moveq	#0,d3
.bends:
	and.w	fl_wrap(a1),d5
	muls	#65536/CAMERA_HEIGHT,d5		; d5 = sideways shift per line, 16.16
	moveq	#0,d6
	move.w	fl_left(a1),d6
	swap	d6
	move.l	d5,d0
	asr.l	#1,d0
	add.l	d0,d6				; d6 = bitmap column at the left, 16.16, for the middle of line 0
	move.l	fl_colours(a1),a2
	lea	floor_z,a1
	lea	floor_columns-COLUMN_MIN*4,a3
	move.w	d4,a4				; a4 = camera z
	move.w	#LINE_BYTES-FETCH_BYTES,a5
	moveq	#0,d4				; d4 = last line's byte offset in its row
	move.w	#FLOOR_LINES-1,d7
.line:
	move.w	(a1)+,d0			; distance
	move.w	a4,d1
	add.w	d0,d1
	btst	#FLOOR_BAND_BIT,d1
	bne.s	.odd
	move.w	(a2)+,fc_colour0+2(a0)
	move.w	(a2)+,fc_colour9+2(a0)
	move.w	(a2)+,fc_colour11+2(a0)
	addq.l	#6,a2
	bra.s	.coloured
.odd:
	addq.l	#6,a2
	move.w	(a2)+,fc_colour0+2(a0)
	move.w	(a2)+,fc_colour9+2(a0)
	move.w	(a2)+,fc_colour11+2(a0)
.coloured:
	muls	d3,d0
	swap	d0				; bend at this distance
	move.l	d6,d2
	add.l	d5,d6
	swap	d2
	sub.w	d0,d2				; bitmap column at the left of the screen
	add.w	d2,d2
	add.w	d2,d2
	move.l	(a3,d2.w),d0			; d0 = BPLCON1 : byte offset
	move.w	d0,d1
	sub.w	d4,d1
	add.w	a5,d1
	move.w	d1,fc_modulo+2-FLOOR_COPPER(a0)
	move.w	d0,d4
	swap	d0
	move.w	d0,fc_scroll+2(a0)
	lea	FLOOR_COPPER(a0),a0
	dbra	d7,.line

	move.l	(sp)+,a1
	move.l	(sp)+,a0
	moveq	#0,d0				; the first line's offset, from the modulo that led to it
	move.w	fc_modulo+2-FLOOR_COPPER(a0),d0
	sub.w	#LINE_BYTES-FETCH_BYTES+2,d0	; 2: the extra word at the left
	add.l	fl_gfx(a1),d0
	move.w	(sp)+,fc_modulo+2-FLOOR_COPPER(a0)
	rts

