; coast.s - the sea beside the road
;
; The road is a picture that never changes (floor.s), in four colours: what is beside it, two for the kerbs, and tarmac. The kerbs' two are the same on both sides of the road and all the way along it. So with blue
; and white kerbs there can be a sea with foam on it, to the left of the road, that takes no time at all to show: it is painted into the picture, a row for each distance.
;
; A stage can have several pieces of coast (COAST below). Where one begins the rows are painted from the horizon on, each when the shore has come as near as that row is, and where it ends they are cleared in the
; same way. So the shore comes nearer as everything does, and only a few rows change in each update. On the title the sea of the first stage goes on for ever.
;
; Under a bridge there is water on both sides, in colours of its own (bridge.s). Light on the waves there is white, as it is in the kerbs and the lane lines everywhere: that is painted in the same way (glint_update).
;
; What floats is only put on the horizon where there is sea (coast_there). Its place in a pattern has COAST_FLOATS taken off: make_stages.py.

COAST_ABOVE	equ	BACKDROP_LINES*256+512		; bytes in front of the first row: make_floor.py
COAST_ROWS	equ	ALL_ROWS			; rows of the picture that are ever seen,
COAST_FIRST	equ	FIRST_ROW			; and the first that there is
COAST_MOST	equ	6				; rows for each update. The nearest go by faster than that, but there the sea is off the screen
COAST_FLOATS	equ	4096
COAST_FAR	equ	FAR_ROWS-COAST_FIRST		; far ones, which are half as wide
GLINT_EDGE	equ	150				; from the middle of the road to where the waves begin under a bridge
COAST_GAP	equ	5200				; from the end of one to the next, at least: one has to be gone before the other can come into view

; one place's: its number, and from the middle of the road to the water
COAST_PLACE	macro
	dc.w	\1,\2*64/ROAD_HEIGHT
COAST_LAST	set	-COAST_GAP
	endm
; a piece of coast: the stage's length, and where it begins and ends. It has to be gone before the fork
COAST		macro
	dc.l	\1-(\2),\1-(\3)
	iflt	(\2)-COAST_LAST-COAST_GAP
	fail	"too near to the coast before it"
	endc
	iflt	\1-(\3)-11800
	fail	"a coast at the fork"
	endc
COAST_LAST	set	\3
	endm
coasts:
	COAST_PLACE 0,195				; the beach: a dune in the middle of it, and inland after the bridge
	COAST	STAGE_1,0,19000
	COAST	STAGE_1,26000,46000
	COAST	STAGE_1,52000,63300
	dc.l	0
	COAST_PLACE 11,225				; Norway: along the fjord, and over it
	COAST	STAGE_12,9000,21000
	COAST	STAGE_12,28000,45000
	COAST	STAGE_12,51000,60000
	dc.l	0
	COAST_PLACE 16,225				; Venice
	COAST	STAGE_17,9000,24000
	COAST	STAGE_17,30000,47000
	COAST	STAGE_17,54000,69000
	dc.l	0
	COAST_PLACE 17,225				; Monaco: the harbour, on both sides of the tunnel
	COAST	STAGE_18,9000,27000
	COAST	STAGE_18,48000,64000
	dc.l	0
	COAST_PLACE 19,225				; Greece
	COAST	STAGE_20,9000,26000
	COAST	STAGE_20,33000,47000
	COAST	STAGE_20,54000,68000
	dc.l	0
	dc.w	-1

; a6 = CUSTOM. Changes d0-d7/a0-a3
coast_update:
	move.w	place,d0
	bne.s	.a_race
	tst.w	phase
	bne.s	.a_race
	lea	coasts+4(pc),a0			; the title: all of it, and the race begins with that
	move.l	a0,coast_at
	move.w	coasts+2(pc),coast_edge
	clr.w	coast_place
	cmp.w	#COAST_FIRST,coast_gone
	beq.s	.sea_there
	bsr	coast_begin
.sea_there:
	sf	coast_leaves
	move.w	#COAST_ROWS,d5
	moveq	#COAST_FIRST,d6
	bra	.known
.a_race:
	cmp.w	coast_place(pc),d0
	beq.s	.same_place
	move.w	d0,coast_place			; another place: which are its coasts?
	lea	coasts(pc),a0
.find:
	move.w	(a0)+,d1
	bmi.s	.has_none
	move.w	(a0)+,d2
	cmp.w	d0,d1
	beq.s	.found
.pass:
	tst.l	(a0)+
	bne.s	.pass
	bra.s	.find
.has_none:
	lea	no_coast(pc),a0
	move.w	coast_edge(pc),d2
.found:
	move.l	a0,coast_at
	tst.b	coast_wet			; is there anything left of the last?
	beq.s	.is_dry
	st	coast_leaves
	move.w	#COAST_FIRST,coast_gone
	move.w	#COAST_ROWS,coast_made
	bra.s	.same_place
.is_dry:
	move.w	d2,coast_edge
.same_place:
	move.w	#COAST_ROWS,d5
	move.w	d5,d6
	tst.b	coast_leaves
	bne.s	.known
	move.l	coast_at(pc),a0
	tst.l	(a0)
	beq	.done
	move.l	checkpoint,d2			; how far on is there sea? d5 = the first row that is not as far as its beginning,
	sub.l	travelled,d2
	move.l	d2,d0
	sub.l	(a0),d0
	bsr	.row
	move.w	d0,d5
	move.l	d2,d0				; d6 = and its end
	sub.l	4(a0),d0
	bsr	.row
	move.w	d0,d6
.known:
	moveq	#COAST_MOST-1,d7
.next:
	move.w	coast_gone(pc),d0
	cmp.w	d6,d0
	bge.s	.paint
	cmp.w	coast_made(pc),d0
	bge.s	.paint
	addq.w	#1,coast_gone
	moveq	#0,d4
	bsr	coast_row
	cmp.w	#COAST_ROWS,coast_gone
	blt.s	.again
	bsr.s	coast_begin			; that was all of it
	sf	coast_wet
	tst.b	coast_leaves
	bne.s	.new_place
	addq.l	#8,coast_at
	rts
.new_place:
	sf	coast_leaves
	move.w	#-1,coast_place			; (now for its width)
	rts
.paint:
	move.w	coast_made(pc),d0
	cmp.w	d5,d0
	bge.s	.done
	tst.b	glint_left			; nor while waves on this side are being taken away: a race can end on a bridge
	bne.s	.done
	move.w	set_loaded,d1			; not before its colours are there
	cmp.w	place,d1
	bne.s	.done
	addq.w	#1,coast_made
	st	coast_wet
	moveq	#-1,d4
	bsr	coast_row
.again:
	dbra	d7,.next
.done:
	rts
.row:
	cmp.l	#Z_ONE*ROAD_HEIGHT/COAST_FIRST,d0
	blt	row_at
	moveq	#COAST_FIRST,d0
	rts

coast_begin:
	move.w	#COAST_FIRST,coast_gone
	move.w	#COAST_FIRST,coast_made
	rts

; is there sea on the horizon? out: Z clear if so. Changes d0/a2
coast_there:
	move.w	set_loaded,d0
	cmp.w	place,d0
	bne.s	.none
	tst.w	d0
	bne.s	.look
	tst.w	phase
	bne.s	.look
	moveq	#1,d0
	rts
.look:
	cmp.w	coast_place(pc),d0
	bne.s	.none
	move.l	checkpoint,d0
	sub.l	travelled,d0
	sub.l	#Z_FAR,d0
	move.l	coast_at(pc),a2
.piece:
	tst.l	(a2)
	beq.s	.none
	cmp.l	(a2)+,d0
	bgt.s	.none				; it begins further on
	sub.l	#COAST_SHORE,d0
	cmp.l	(a2)+,d0
	blt.s	.ended
	moveq	#1,d0
	rts
.ended:
	add.l	#COAST_SHORE,d0			; not there, then
	bra.s	.piece
.none:
	moveq	#0,d0
	rts

; what floats goes the same way as the bike, the slower the further out it is, and weaves from side to side. It stays where there is sea, and does not sail over the horizon. In a place with a coast nothing else is
; as far to the left. Changes d0-d5/a0-a1
COAST_SHORE	equ	256				; nor nearer to where the sea ends than this
COAST_OUT	equ	285				; it comes no nearer to the road than this
coast_sail:
	move.w	place,d0
	cmp.w	set_loaded,d0			; (beside the road there may be things of the next place already)
	bne	.done
	move.l	coast_at(pc),a0
	cmp.l	#no_coast,a0
	beq	.done
	move.w	ticks,d5			; d5 = fiftieths since the last time
	add.w	d5,coast_ticks
	move.w	d5,d4				; d4 = to the side
	btst	#5,coast_ticks+1
	beq.s	.to_the_right
	neg.w	d4
.to_the_right:
	move.w	#Z_FAR-8,d3			; d3 = how far away it may be,
	moveq	#0,d1
	tst.w	phase
	beq.s	.far_enough
	move.l	checkpoint,d0
	sub.l	travelled,d0
	move.l	d0,d1
	sub.l	(a0),d1
	sub.l	4(a0),d0
	sub.l	#COAST_SHORE,d0
	cmp.l	#Z_FAR-8,d0
	bge.s	.far_enough
	move.w	d0,d3
.far_enough:
	cmp.l	#Z_FAR,d1
	ble.s	.near_enough
	move.w	#Z_FAR,d1
.near_enough:
	move.w	d1,a1				; a1 = and how near: what is left of the coast before it stays where it is
	lea	objects+ob_x,a0
	moveq	#SCENERY-1,d2
	bsr.s	.all
	move.w	extras_used,d2
	subq.w	#1,d2
	bmi.s	.done
	lea	objects+OBJECT*EXTRA_AT+ob_x,a0
.all:
	move.w	(a0),d0
	cmp.w	#-COAST_OUT+5,d0
	bgt.s	.next
	move.w	d0,d1
	asr.w	#6,d0
	add.w	#18,d0
	add.w	d4,d1
	cmp.w	#-COAST_OUT,d1
	ble.s	.far_out
	move.w	#-COAST_OUT,d1
.far_out:
	move.w	d1,(a0)
	cmp.w	#20,speed			; (it waits for him)
	blt.s	.next
	cmp.w	ob_z-ob_x(a0),a1
	bgt.s	.next
	muls	d5,d0
	add.w	ob_z-ob_x(a0),d0
	cmp.w	d3,d0
	bge.s	.next
	move.w	d0,ob_z-ob_x(a0)
.next:
	lea	OBJECT(a0),a0
	dbra	d2,.all
.done:
	rts
coast_ticks:	dc.w	0

no_coast:	dc.l	0
coast_at:	dc.l	coasts+4			; the piece that comes next or is there
coast_place:	dc.w	-1				; the place that is for,
coast_edge:	dc.w	195*64/ROAD_HEIGHT		; and how far from the road the water is there
coast_gone:	dc.w	COAST_FIRST			; rows from the horizon to where it has ended,
coast_made:	dc.w	COAST_FIRST			; and to where it has begun
coast_wet:	dc.b	0				; not 0: some of the picture is sea
coast_leaves:	dc.b	0				; not 0: all of it has to go

; one row, in both bands. d0.w = which, d4 = -1: sea, 0: none. Changes d0-d4/a0-a3
coast_row:
	move.w	d5,-(sp)
	move.w	d4,d5
	bsr.s	.this
	move.w	(sp)+,d5
	rts
.this:
	move.w	d0,a3				; (which waves)
	move.w	d0,d2
	add.w	d2,d2
	addq.w	#1,d2
	mulu	coast_edge(pc),d2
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

GLINT_MOST	equ	9				; rows for each update: less is written for each of these
GLINTS		equ	4				; for each side of a row
; waves under the bridge, beside the road. Called after coast_update and bridge_update. Changes d0-d7/a0-a3
glint_update:
	move.w	glint_made(pc),d5		; d5 = the first row that should have none yet,
	move.w	#COAST_ROWS,d6			; d6 = and the first that should still have some
	tst.w	bridge_on
	beq.s	.no_bridge
	move.w	water_to,d5
	move.w	water_from,d6
.no_bridge:
	tst.b	glint_wet
	bne.s	.known
	tst.w	bridge_on
	beq.s	.done
	cmp.w	#COAST_FIRST,d6			; only from the beginning
	bgt.s	.done
	move.l	#COAST_FIRST<<16|COAST_FIRST,glint_gone
	cmp.l	#no_coast,coast_at		; where there is a coast, that is the water on the left
	seq	glint_left
.known:
	moveq	#GLINT_MOST-1,d7
.next:
	move.w	glint_gone(pc),d0
	cmp.w	d6,d0
	bge.s	.paint
	cmp.w	glint_made(pc),d0
	bge.s	.paint
	addq.w	#1,glint_gone
	moveq	#0,d4
	bsr.s	glint_row
	bra.s	.again
.paint:
	move.w	glint_made(pc),d0
	cmp.w	d5,d0
	bge.s	.end
	addq.w	#1,glint_made
	st	glint_wet
	moveq	#-1,d4
	bsr.s	glint_row
.again:
	dbra	d7,.next
.end:
	tst.w	bridge_on			; all gone?
	bne.s	.done
	move.w	glint_gone(pc),d0
	cmp.w	glint_made(pc),d0
	blt.s	.done
	clr.w	glint_wet			; (and glint_left)
.done:
	rts

; one row, in both bands. d0.w = which, d4 = -1: waves, 0: none. Changes d0-d4/a0-a3
glint_row:
	movem.w	d5-d7,-(sp)
	bsr.s	.this
	movem.w	(sp)+,d5-d7
	rts
.this:
	move.w	d0,d5
	mulu	#7,d5				; d5 = something that is different for each row
	move.w	d0,d2
	add.w	d2,d2
	addq.w	#1,d2
	mulu	#GLINT_EDGE*64/ROAD_HEIGHT,d2
	lsr.l	#7,d2
	lsr.w	#4,d2
	addq.w	#1,d2				; d2 = words from the middle of the road to what is beside it
	lea	road_gfx+COAST_ABOVE+32,a0	; a0 = the middle of the row
	moveq	#64,d1				; d1 = bytes from the even band to the odd one
	moveq	#16,d3				; d3 = words from the middle to the end
	sub.w	#FAR_ROWS,d0
	blt.s	.far
	add.l	#COAST_FAR*256+32,a0
	add.w	d0,d0
	move.w	#256,d1
	moveq	#32,d3
	bra.s	.place
.far:
	add.w	#COAST_FAR,d0
.place:
	ext.l	d0
	lsl.l	#8,d0
	add.l	d0,a0
	bsr.s	.band
	add.w	d1,a0
	addq.w	#3,d5
.band:
	moveq	#GLINTS-1,d7
	move.w	d2,d6				; d6 = words from the middle
.glint:
	moveq	#3,d0
	and.w	d5,d0
	add.w	d6,d0
	bsr.s	.one
	not.w	d0				; the other side of the road
	tst.b	glint_left
	beq.s	.right_only
	bsr.s	.one
.right_only:
	addq.w	#3,d6
	addq.w	#5,d5
	dbra	d7,.glint
	rts
.one:						; at word d0
	cmp.w	d3,d0
	bge.s	.outside
	move.w	d0,a1
	add.w	a1,a1
	add.l	a0,a1
	move.w	d0,a2				; (d0 stays)
	add.w	d5,d0
	lsr.w	#1,d0
	and.w	#7,d0
	add.w	d0,d0
	move.w	glints(pc,d0.w),d0
	and.w	d4,d0
	move.w	d0,(a1)
	move.w	d0,128(a1)
	move.w	a2,d0
.outside:
	rts
glints:		dc.w	$0ff0,$3c00,$00fe,$1f80,$07c0,$7ff0,$001e,$03f8
glint_gone:	dc.w	COAST_FIRST			; rows from the horizon to where the water has ended,
glint_made:	dc.w	COAST_FIRST			; (after it) and to where it has begun
glint_wet:	dc.b	0				; not 0: there are some
glint_left:	dc.b	0				; on the left as well
