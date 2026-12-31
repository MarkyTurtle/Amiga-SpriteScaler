; finer.s - with chip memory to spare: the sizes that share a picture get one of their own, made here
;
; To save memory the steps from one size to the next share pictures (SHARED in make_ladder.py): something near grows by up to 30% at once. If there is chip memory that nothing else is in, the ones between are
; made from the next larger one, a few lines in each update, once a stage has been loaded. Lines and columns are left out for that, spread evenly. In large pictures always two beside each other, so that a
; checkerboard of two colours stays one. The jumps that show most come first (fine_order), and it goes on until all have been done or the memory is full.
;
; A fast machine draws them in tiles as well (draw_tiled), so that everything has exactly the right size. A slow one draws one picture, which is less work than the tiles that it has without this.
;
; The landmarks are cut into pieces that have to fit, so they grew in the same large steps. With a picture for every step, a little too large, each piece can stand where it should, as the blocks of a gateway do: compose.s.

FINE_WORK	equ	32				; words of a plane for each update, on a slow machine
FINE_PAIRS	equ	48				; from this size on two lines are left out at a time
FINE_LEAST	equ	8*1024				; less memory than this is not worth it
FINE_LOW	equ	24				; lines: what is lower needs no tiles

	rsreset					; at the start of the memory for it: what has been worked out for the picture that is being made
fb_runs		rs.l	2*40				; the lines to take: the first and how many, for each run
fb_across	rs.l	2*40				; the same for the columns
fb_words	rs.w	3*64+20				; for each word: how many pieces it is made of, less 1, and for each where it comes from, how far it is shifted, and which bits
fb_entries	rs.b	LADDER_ENTRY*5			; of a landmark's pieces, until all are there
FINE_BUFFER	rs.b	0

; where may it work? After everything else that is in the spare chip memory. in: d0.l = bytes from more_area on, d1.l = bytes in use. Changes d0-d1/a0
fine_setup:
	move.l	fine_end(pc),-(sp)
	clr.l	fine_end
	move.l	more_area,a0
	add.l	d0,a0
	sub.l	d1,d0
	cmp.l	#FINE_LEAST,d0
	blt.s	.none
	move.l	a0,fine_end
	sub.l	d0,a0
	move.l	a0,fine_area
.none:
	move.l	(sp)+,d0
	cmp.l	fine_end(pc),d0			; the same as before (rich.s): then the pictures that are there are in use, and have to stay
	beq.s	fine_kept
; a set is about to go: so do its pictures here. Changes nothing
fine_stop:
	clr.l	fine_at				; and fine_tier
	clr.w	fine_ladder
	clr.w	fine_lines
	sf	fine_done
	move.w	#STEPS-1,fine_step
	clr.w	fine_piece
	move.l	fine_area(pc),fine_free
	add.l	#FINE_BUFFER,fine_free
fine_kept:
	rts

; is there time for tiles? Not on a slow machine that makes sizes of its own, and not for a while after an update for which no picture was waiting any more. Then the sizes that share a picture are drawn as they are
TILES_WAIT	equ	50				; fiftieths
tiles_update:
	move.b	fast_machine,tiles_fine
	bne.s	.if_there_is_time
	tst.l	fine_end
	bne.s	.none
.if_there_is_time:
	tst.w	buffers_ready
	bne.s	.ahead
	move.w	#TILES_WAIT,tiles_wait
.ahead:
	move.w	ticks,d0
	sub.w	d0,tiles_wait
	bpl.s	.none
	clr.w	tiles_wait
	st	tiles_on
	rts
.none:
	sf	tiles_on
	rts
tiles_wait:	dc.w	0

; some of it, if there is time. After load_sets. Changes d0-d7/a0-a5
fine_update:
	bsr.s	tiles_update
	tst.l	fine_end
	beq.s	.no
	tst.b	fine_done
	bne.s	.no
	tst.w	set_loading
	bpl.s	.no
	move.w	set_loaded,d0
	bmi.s	.no
	moveq	#FINE_WORK,d0
	tst.w	buffers_ready			; only if there is a picture waiting: there is no hurry
	beq.s	.no
	tst.b	fast_machine
	beq.s	.slow
	lsl.w	#2,d0
.slow:
	move.w	d0,fine_time
.more:
	tst.w	fine_lines
	bne.s	.lines
	bsr	fine_next
	tst.w	fine_lines
	beq.s	.no				; (all done, or a long search)
.lines:
	bsr	fine_line
	tst.w	fine_time
	bgt.s	.more
.no:
	rts

; the step, and how many it is from the one whose picture it shares
fine_order:	dc.b	10,1,11,2,7,1,8,2,13,1,15,1,4,1,5,2,17,1,1,1,2,2,19,1,21,1,23,1,0,0
fine_counts:						; for each place: things in the set, in the part for more memory, and a landmark's pieces
	FINE_COUNTS
	even

; the next picture to make. out: fine_lines = 0: none now
fine_next:
	moveq	#64-1,d7				; not too many at once
.look:
	move.w	fine_at(pc),d0
	move.b	fine_order(pc,d0.w),d2		; d2 = step
	beq	fine_landmark
	ext.w	d2
	move.b	fine_order+1(pc,d0.w),d3
	ext.w	d3				; d3 = how many steps from the one whose picture it shares
	move.w	fine_tier(pc),d1
	cmp.w	#1,d1
	bgt.s	.next_step
	cmp.w	tiers_loaded,d1
	bgt.s	.next_step
	move.w	set_loaded,d0
	move.w	d0,d4
	add.w	d0,d0
	add.w	d4,d0
	add.w	d1,d0
	moveq	#0,d4
	lea	fine_counts(pc),a0
	move.b	(a0,d0.w),d4
	move.w	fine_ladder(pc),d5
	cmp.w	d4,d5
	bge.s	.next_tier
	addq.w	#1,fine_ladder
	lea	set_area,a4
	tst.w	d1
	beq.s	.of_the_set
	move.l	more_area,a4
.of_the_set:
	add.l	set_ladders(a4),a4
	mulu	#STEPS,d5
	add.w	d2,d5
	lsl.l	#5,d5				; (LADDER_ENTRY)
	add.l	d5,a4				; a4 = its entry
	move.w	d3,d0
	lsl.w	#5,d0
	move.l	a4,a3
	sub.w	d0,a3				; a3 = that of the larger one
	move.l	le_image(a3),d0
	cmp.l	le_image(a4),d0
	bne.s	.skip				; it has one
	tst.l	le_mask(a4)
	beq.s	.skip
	add.w	d3,d3
	move.w	.shares-2(pc,d3.w),d6
	moveq	#0,d5
	bsr	fine_begin
	beq.s	.skip				; no room: a smaller one may fit
	move.l	a4,fine_to
	rts
.next_tier:
	clr.w	fine_ladder
	addq.w	#1,fine_tier
	bra.s	.skip
.next_step:
	clr.w	fine_tier
	clr.w	fine_ladder
	addq.w	#2,fine_at
.skip:
	dbra	d7,.look
	rts
.shares:	dc.w	60097,55109			; 2^(-1/8) and 2^(-2/8), * 65536

; the pieces of a landmark, from the smallest size up, as each is made from the picture of a larger one that is still in use
fine_landmark:
	moveq	#0,d5
	cmp.w	#2,tiers_loaded
	bne	.finished
	move.w	set_loaded,d0
	move.w	d0,d4
	add.w	d0,d0
	add.w	d4,d0
	lea	fine_counts+2(pc),a0
	move.b	(a0,d0.w),d5
	beq	.finished
	move.w	fine_step(pc),d2
	beq	.finished
	move.w	fine_piece(pc),d1
	move.l	huge_area,a4
	add.l	set_ladders(a4),a4
	move.w	d2,d0
	lsl.w	#5,d0
	add.w	d0,a4				; a4 = the whole, in this size
	cmp.w	d5,d1
	bge.s	.all_pieces
	addq.w	#1,d1
	move.w	d1,d0
	mulu	#STEPS*LADDER_ENTRY,d0
	add.l	d0,a4
	lea	-LADDER_ENTRY(a4),a3
	move.b	.from-1(pc,d2.w),d0
	ext.w	d0
	move.w	.scales(pc,d0.w),d6
	moveq	#1,d5
	bsr	fine_begin
	beq.s	.finished			; the memory is full
	move.w	fine_piece(pc),d0
	lsl.w	#5,d0
	move.l	fine_area(pc),a0
	add.w	#fb_entries,d0
	add.w	d0,a0
	move.l	a0,fine_to
	addq.w	#1,fine_piece
	rts
.all_pieces:						; now they can take the place of the others
	clr.w	le_height(a4)			; at the exact scale, not in steps
	cmp.w	#1,d2
	bne.s	.not_the_largest
	clr.w	-LADDER_ENTRY+le_height(a4)
.not_the_largest:
	move.l	fine_area(pc),a0
	lea	fb_entries(a0),a0
	subq.w	#1,d5
.piece:
	lea	STEPS*LADDER_ENTRY(a4),a4
	move.l	a4,a1
	moveq	#LADDER_ENTRY/4-1,d0
.copy:
	move.l	(a0)+,(a1)+
	dbra	d0,.copy
	dbra	d5,.piece
	clr.w	fine_piece
	subq.w	#1,fine_step
	bra	fine_landmark
.finished:
	st	fine_done
	rts
.scales:	dc.w	62757,57548,52772		; 2^(-1/16), 2^(-3/16), 2^(-5/16): the largest that it is ever seen at in this step, from the picture of the one before
.from:							; for steps 1 to 24: twice how far the one before it is from the one whose picture it shares
	dc.b	0,2,4,0,2,4,0,2,4,0,2,4,0,2,0,2,0,2,0,2,0,2,0,2
	even

; get ready to make one. in: a3 = LADDER_ENTRY of the larger one, a4 = what it is for, d6.w = share of its size, * 65536, d5 = not 0: a landmark's piece: never too small, and its hot spot is its middle.
; out: Z set: there is no room. Changes d0-d6/a0-a2
fine_begin:
	move.w	le_width(a3),d0
	move.w	le_height(a3),d1
	mulu	d6,d0
	mulu	d6,d1
	move.l	#$8000,d2
	tst.w	d5
	beq.s	.round
	move.l	#$ffff,d2
.round:
	add.l	d2,d0
	add.l	d2,d1
	swap	d0				; d0 = width,
	swap	d1				; d1 = height
	moveq	#15,d2
	add.w	d0,d2
	lsr.w	#4,d2				; d2 = words
	move.w	d2,d3
	mulu	#PLANES*2,d3			; d3 = bytes for a line
	move.w	d3,d4
	mulu	d1,d4				; d4 = and for all
	move.l	fine_free(pc),a1
	lea	fine_entry(pc),a0
	move.l	a1,(a0)+			; le_image
	add.l	d4,a1
	tst.l	le_mask(a3)
	beq.s	.solid
	move.l	a1,(a0)+			; le_mask
	add.l	d4,a1
	bra.s	.masked
.solid:
	clr.l	(a0)+
.masked:
	cmp.l	fine_end(pc),a1
	bhi	.no_room
	move.l	a1,fine_after
	move.w	d2,(a0)+			; le_words
	move.w	d1,(a0)+			; le_height
	tst.w	d5
	bne.s	.middle
	move.w	le_hotx(a3),d4
	bsr.s	.moved
	move.w	d4,(a0)+			; le_hotx
	move.w	le_hoty(a3),d4
	cmp.w	le_height(a3),d4
	bne.s	.not_the_foot
	move.w	d1,(a0)+			; le_hoty
	bra.s	.hot
.not_the_foot:
	bsr.s	.moved
	move.w	d4,(a0)+
	bra.s	.hot
.moved:						; (it can be below 0)
	move.w	d4,-(sp)
	bpl.s	.above
	neg.w	d4
.above:
	mulu	d6,d4
	add.l	#$8000,d4
	swap	d4
	tst.w	(sp)+
	bpl.s	.right
	neg.w	d4
.right:
	rts
.middle:
	move.w	d0,d4
	lsr.w	#1,d4
	move.w	d4,(a0)+
	move.w	d1,d4
	lsr.w	#1,d4
	move.w	d4,(a0)+
.hot:
	move.w	d3,(a0)+			; le_rowbytes
	move.w	d0,(a0)+			; le_width
	clr.l	(a0)+
	clr.l	(a0)+
	clr.l	(a0)+				; (with le_closer and le_tiled)
	move.l	le_image(a3),fine_from
	move.w	le_words(a3),d4
	add.w	d4,d4
	move.w	d4,fine_plane
	move.w	le_rowbytes(a3),fine_row
	move.w	d1,fine_lines

	move.l	fine_area(pc),a0		; which lines, and which columns
	move.l	a0,fine_run
	clr.w	fine_done_lines
	move.w	d0,-(sp)
	move.w	le_height(a3),d0
	bsr	fine_runs
	move.w	(sp)+,d1
	move.w	le_width(a3),d0
	move.l	fine_area(pc),a0
	lea	fb_across(a0),a0
	move.l	a0,a2
	bsr	fine_runs

; each word, from the runs of columns
	move.l	fine_area(pc),a1
	lea	fb_words(a1),a1
	moveq	#0,d0				; d0 = pixel of the new one,
	move.l	a1,a0				; a0 = where the number of pieces of this word goes
	move.w	#-1,(a1)+
.run:
	movem.w	(a2)+,d1-d2			; d1 = pixel of the old one, d2 = how many
	tst.w	d2
	beq.s	.words_done
.piece:
	moveq	#15,d3
	and.w	d0,d3				; d3 = where in its word
	bne.s	.same_word
	tst.w	(a0)
	bmi.s	.same_word			; (the first)
	move.l	a1,a0
	move.w	#-1,(a1)+
.same_word:
	moveq	#16,d4
	sub.w	d3,d4
	cmp.w	d2,d4
	ble.s	.fits
	move.w	d2,d4				; d4 = pixels in this piece
.fits:
	moveq	#15,d5
	and.w	d1,d5
	move.w	d1,d6
	lsr.w	#4,d6
	add.w	d6,d6				; from this word on,
	sub.w	d3,d5
	neg.w	d5				; shifted right by so much: d3 - d5
	bmi.s	.to_the_left
	subq.w	#2,d6				; or one word before
	bra.s	.shift_known
.to_the_left:
	add.w	#16,d5
.shift_known:
	move.w	d6,(a1)+
	move.w	d5,(a1)+
	moveq	#-1,d5
	lsr.w	d3,d5
	add.w	d4,d3
	moveq	#-1,d6
	lsr.w	d3,d6
	not.w	d6
	and.w	d6,d5
	move.w	d5,(a1)+			; and these bits of it
	addq.w	#1,(a0)
	add.w	d4,d0
	add.w	d4,d1
	sub.w	d4,d2
	bne.s	.piece
	bra.s	.run
.words_done:
	moveq	#1,d0
	rts
.no_room:
	moveq	#0,d0
	rts

; what stays if d0.w lines become d1.w: runs of them, the first and how many, then 0 and 0. in: a0 = where to. Changes d0-d5/a0
fine_runs:
	move.w	d0,d2
	sub.w	d1,d2				; d2 = how many have to go
	moveq	#1,d3				; one at a time,
	cmp.w	#FINE_PAIRS,d0
	blt.s	.single
	addq.w	#1,d2
	lsr.w	#1,d2
	moveq	#2,d3				; or two
.single:
	sub.w	d0,d1
	neg.w	d1				; d1 = lines still to go
	moveq	#0,d4				; d4 = the first of the run
	move.w	d2,d5
	beq.s	.last
	move.w	d0,-(sp)
	move.w	d2,-(sp)
	moveq	#1,d5				; the places in the middle of so many equal parts
.gap:
	move.w	2(sp),d0
	mulu	d5,d0
	move.w	(sp),d2
	add.w	d2,d2
	divu	d2,d0				; d0 = the first that goes
	move.w	d4,(a0)+
	move.w	d0,d2
	sub.w	d4,d2
	move.w	d2,(a0)+
	cmp.w	d1,d3				; (if the number is odd the last time only one)
	ble.s	.as_many
	move.w	d1,d3
.as_many:
	add.w	d3,d0
	move.w	d0,d4
	sub.w	d3,d1
	addq.w	#2,d5
	tst.w	d1
	bne.s	.gap
	addq.l	#2,sp
	move.w	(sp)+,d0
.last:
	move.w	d4,(a0)+
	sub.w	d4,d0
	move.w	d0,(a0)+
	clr.l	(a0)
	rts

; one line of it. Changes d0-d7/a0-a5
fine_line:
	move.l	fine_run(pc),a0			; which line of the larger one?
	movem.w	(a0),d0-d1
	move.w	fine_done_lines(pc),d2
	add.w	d2,d0
	addq.w	#1,d2
	cmp.w	d1,d2
	blt.s	.same_run
	addq.l	#4,fine_run
	moveq	#0,d2
.same_run:
	move.w	d2,fine_done_lines
	mulu	fine_row(pc),d0
	move.l	fine_from(pc),a0
	add.l	d0,a0				; a0 = it

	lea	fine_entry(pc),a4
	move.w	le_height(a4),d0
	sub.w	fine_lines(pc),d0
	mulu	le_rowbytes(a4),d0
	move.l	le_image(a4),a1
	add.l	d0,a1				; a1 = the new one
	move.l	a1,a5
	move.l	le_mask(a4),a4
	add.l	d0,a4				; a4 = its mask
	move.w	fine_entry+le_words(pc),d7
	subq.w	#1,d7				; d7 = words less 1
	moveq	#PLANES-1,d6
.plane:
	move.l	fine_area(pc),a3
	lea	fb_words(a3),a3
	move.w	d7,d5
.word:
	move.w	(a3)+,d4
	moveq	#0,d3
.piece:
	move.w	(a3)+,d0
	move.l	(a0,d0.w),d1
	move.w	(a3)+,d2
	lsr.l	d2,d1
	and.w	(a3)+,d1
	or.w	d1,d3
	dbra	d4,.piece
	move.w	d3,(a1)+
	dbra	d5,.word
	add.w	fine_plane(pc),a0
	dbra	d6,.plane

	tst.l	fine_entry+le_mask
	beq.s	.no_mask
	move.w	d7,d3				; the mask: what any of the planes has, three times
	addq.w	#1,d3
	add.w	d3,d3
	lea	(a5,d3.w),a1
	lea	(a1,d3.w),a2
	lea	(a4,d3.w),a3
	move.w	d7,d5
.mask:
	move.w	(a5)+,d0
	or.w	(a1)+,d0
	or.w	(a2)+,d0
	move.w	d0,(a4)+
	move.w	d0,(a3)+
	move.w	d0,-2(a3,d3.w)
	dbra	d5,.mask
.no_mask:
	move.w	d7,d0
	addq.w	#1,d0
	mulu	#PLANES+1,d0
	sub.w	d0,fine_time
	subq.w	#1,fine_lines
	bne.s	.done

; that was the last: from now on this is what is drawn in that size
	move.l	fine_after(pc),fine_free
	lea	fine_entry(pc),a0
	move.l	fine_to(pc),a4
	move.l	a4,a1
	moveq	#LADDER_ENTRY/4-1,d0
.copy:
	move.l	(a0)+,(a1)+
	dbra	d0,.copy
	move.w	fine_at(pc),d0
	lea	fine_order(pc),a0
	move.b	1(a0,d0.w),d1
	beq.s	.done				; (a landmark)
	move.b	(a0,d0.w),d0
	ext.w	d0
	moveq	#0,d2
	cmp.b	#1,d1
	bne.s	.own
	tst.b	fast_machine			; and the larger one does not need tiles any more on a slow machine. On a fast one they all have them
	beq.s	.larger
	cmp.w	#FINE_LOW,-LADDER_ENTRY+le_height(a4)
	blt.s	.larger
	move.w	d0,d2
	add.w	d2,d2
	move.w	fine_scales-2(pc,d2.w),d2
.larger:
	move.w	d2,-LADDER_ENTRY+le_tiled(a4)
.own:
	moveq	#0,d2
	tst.b	fast_machine
	beq.s	.known
	cmp.w	#FINE_LOW,le_height(a4)
	blt.s	.known
	move.w	d0,d2
	add.w	d2,d2
	move.w	fine_scales(pc,d2.w),d2
.known:
	move.w	d2,le_tiled(a4)
.done:
	rts
fine_scales:	dc.w	16384,15024,13777,12634,11585,10624,9742,8933,8192,7512,6889,6317,5793,5312,4871,4467,4096,3756,3444,3158,2896,2656,2435,2233,2048

fine_area:	dc.l	0				; chip memory for them, with FINE_BUFFER first,
fine_end:	dc.l	0				; and its end. 0: there is none
fine_free:	dc.l	0				; where the next one goes
fine_after:	dc.l	0				; and the one after that
fine_from:	dc.l	0				; the larger picture
fine_to:	dc.l	0				; the LADDER_ENTRY it is for
fine_run:	dc.l	0				; the run of lines it is at,
fine_done_lines: dc.w	0				; and how many of that are done
fine_plane:	dc.w	0				; bytes for a plane of a line of the larger one,
fine_row:	dc.w	0				; and for all of them
fine_lines:	dc.w	0				; how many are still to be made. 0: nothing is being made
fine_time:	dc.w	0				; words that there is time for
fine_at:	dc.w	0				; in fine_order,
fine_tier:	dc.w	0				; 0: the set's own things, 1: those for more memory
fine_ladder:	dc.w	0				; and which of them is next
fine_step:	dc.w	0				; the same for a landmark
fine_piece:	dc.w	0
fine_entry:	ds.b	LADDER_ENTRY
fine_done:	dc.b	0
	even
