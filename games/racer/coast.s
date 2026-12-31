; coast.s - the sea beside the road
;
; The road is a picture that never changes (floor.s), in four colours: what is beside it, two for the kerbs, and tarmac. The kerbs' two are the same on both sides of the road and all the way along it. So with blue
; and white kerbs there can be a sea with foam on it, to the left of the road, that takes no time at all to show: it is painted into the picture, a row for each distance.
;
; It ends by having the rows cleared from the horizon on, each when the end has come as near as that row is. So the shore comes nearer as everything does, and only a few rows change in each update.
; A race begins beside it and leaves it behind once, so that is all there is to it. On the title it goes on for ever.

COAST_EDGE	equ	195				; from the middle of the road to the water
COAST_ABOVE	equ	BACKDROP_LINES*256+512		; bytes in front of the first row: make_floor.py
COAST_ROWS	equ	256-HORIZON			; rows of the picture
COAST_FIRST	equ	4				; and the first that there is: FARTHEST_ROW in make_floor.py
COAST_MOST	equ	6				; rows for each update. The nearest go by faster than that, but there the sea is off the screen
COAST_FAR	equ	FAR_ROWS-COAST_FIRST		; far ones, which are half as wide

; a6 = CUSTOM. Changes d0-d7/a0-a3
coast_update:
	move.w	#COAST_ROWS,d6			; d6 = how many rows from the horizon on should have none
	tst.w	place
	bne.s	.wanted
	tst.w	phase
	beq.s	.all_of_it
	move.l	#COAST_END,d1
	sub.l	travelled,d1
	cmp.l	#ROAD_HEIGHT*2,d1
	blt.s	.wanted
	cmp.l	#Z_ONE*ROAD_HEIGHT/COAST_FIRST,d1
	bge.s	.all_of_it
	move.l	#Z_ONE*ROAD_HEIGHT,d6
	divu	d1,d6
	bra.s	.wanted
.all_of_it:
	moveq	#0,d6
.wanted:
	moveq	#COAST_MOST-1,d7
.row:
	move.w	coast_gone(pc),d0
	cmp.w	d6,d0
	beq.s	.is_there
	blt.s	.clear
	clr.l	coast_gone			; a new race: all that is still there is written again
	bra.s	.next
.clear:
	addq.w	#1,coast_gone
	moveq	#0,d5
	bsr.s	coast_row
	bra.s	.next
.is_there:
	tst.w	d6
	bne.s	.done
	tst.w	set_loaded			; not before its colours are there
	bne.s	.done
	move.w	coast_made(pc),d0
	cmp.w	#COAST_ROWS,d0
	bge.s	.done
	addq.w	#1,coast_made
	moveq	#-1,d5
	bsr.s	coast_row
.next:
	dbra	d7,.row
.done:
	rts
coast_gone:	dc.w	0
coast_made:	dc.w	0				; (after it)

; one row, in both bands. d0.w = which, d5 = -1: sea, 0: none. Changes d0-d5/a0-a3
coast_row:
	cmp.w	#COAST_FIRST,d0
	blt	.done
	move.w	d0,a3				; (which waves)
	move.w	d0,d2
	add.w	d2,d2
	addq.w	#1,d2
	mulu	#COAST_EDGE*64/ROAD_HEIGHT,d2
	lsr.l	#7,d2				; d2 = pixels from the middle of the road to the water
	lea	road_gfx+COAST_ABOVE,a0
	moveq	#64,d1				; d1 = bytes from the even band to the odd one
	move.w	#256,d3
	sub.w	#FAR_ROWS,d0
	blt.s	.far
	add.l	#COAST_FAR*256,a0
	add.w	d0,d0
	move.w	#256,d1
	move.w	#512,d3
	bra.s	.place
.far:
	add.w	#COAST_FAR,d0
.place:
	ext.l	d0
	lsl.l	#8,d0
	add.l	d0,a0				; a0 = the row
	sub.w	d2,d3				; d3 = pixels of sea
	bsr.s	.band
	add.w	d1,a0
	addq.w	#5,a3
.band:
	move.l	a0,a1
	lea	128(a0),a2			; the second plane, far or near
	move.w	d3,d0
	lsr.w	#4,d0
	bra.s	.next_word
.word:
	move.w	d5,(a1)+
	moveq	#15,d4
	add.w	d0,d4
	add.w	a3,d4
	add.w	a3,d4
	add.w	a3,d4
	and.w	#15,d4
	add.w	d4,d4
	move.w	coast_waves(pc,d4.w),d4
	and.w	d5,d4
	move.w	d4,(a2)+
.next_word:
	dbra	d0,.word
	moveq	#15,d0				; and what is left of a word, with the foam
	and.w	d3,d0
	moveq	#-1,d4
	lsr.w	d0,d4				; d4 = what stays
	and.w	d4,(a1)
	and.w	d4,(a2)
	tst.w	d5
	beq.s	.done
	not.w	d4
	or.w	d4,(a1)
	move.l	#$00070000,d4			; three pixels of foam, or eight nearby, up to the shore
	cmp.w	#30,a3
	blt.s	.foam
	move.l	#$00ff0000,d4
.foam:
	lsr.l	d0,d4
	or.l	d4,-2(a2)
.done:
	rts
coast_waves:	dc.w	0,0,$0ff0,0,$3c00,0,0,$007f,$e000,0,0,$01f8,0,0,$07c0,0
