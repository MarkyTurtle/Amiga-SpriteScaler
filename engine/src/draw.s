; draw.s - drawing cached images with the blitter. This is the only drawing code that runs every frame.
;
; engine/tests/test_draw.py runs these two routines on an emulated 68000 and blitter, and compares every pixel.

; draw one ladder entry, clipped to the screen and to clip_bottom, and note the rectangle for start_clear.
; in:	d0.w = x of the left edge, d1.w = y of the top (both may be off the screen)
;	a0 = ladder entry, a1 = screen buffer, a4 = next free CLEAR_ENTRY, a6 = CUSTOM
; out:	a4 moved on if anything was drawn. Changes d0-d7/a1-a3
draw_image:
	move.w	le_height(a0),d3		; d3 = lines to draw
	move.l	le_image(a0),a2
	move.l	le_mask(a0),d2
	beq	draw_solid
	move.l	d2,a3

; top and bottom
	tst.w	d1
	bpl.s	.top_done
	add.w	d1,d3				; lose -y lines
	ble	.nothing
	neg.w	d1
	mulu	le_rowbytes(a0),d1
	add.l	d1,a2
	add.l	d1,a3
	moveq	#0,d1
.top_done:
	move.w	clip_bottom,d2
	sub.w	d1,d2				; lines left
	ble	.nothing
	cmp.w	d2,d3
	ble.s	.bottom_done
	move.w	d2,d3
.bottom_done:

; left and right, in whole words. If shifting takes the picture past the end of its last word, the blit is a word wider than
; the image, to catch that. The extra word reads the start of the next row, so its mask is 0 and the modulos step back over it
	moveq	#15,d6
	and.w	d0,d6				; d6 = shift
	asr.w	#4,d0				; d0 = word column, rounded down
	moveq	#15,d5
	add.w	d6,d5
	add.w	le_width(a0),d5
	lsr.w	#4,d5				; d5 = words to blit
	moveq	#0,d7				; d7 = last word mask
	cmp.w	le_words(a0),d5
	bgt.s	.extra_word
	moveq	#-1,d7				; the last word is picture, and nothing in it is shifted out
.extra_word:
	move.w	#-GUARD_WORDS,d2
	sub.w	d0,d2				; words beyond the guard column
	ble.s	.left_done
	sub.w	d2,d5
	ble	.nothing
	moveq	#-GUARD_WORDS,d0
	add.w	d2,d2
	add.w	d2,a2
	add.w	d2,a3
.left_done:
	moveq	#SCREEN_WORDS,d2
	sub.w	d0,d2				; words from here to the right edge
	ble.s	.nothing
	cmp.w	d2,d5
	ble.s	.right_done
	move.w	d2,d5
; the last word is now real image. Its low bits would be shifted into the next row's first word, so drop them
	moveq	#-1,d7
	lsl.w	d6,d7
.right_done:

; destination and modulos
	mulu	#SCREEN_ROW,d1
	add.l	d1,a1
	add.w	d0,d0
	lea	ROW_LEFT(a1,d0.w),a1
	move.w	d5,d1
	add.w	d1,d1				; d1 = bytes blitted per row
	move.w	#PLANE_ROW,d2
	sub.w	d1,d2				; d2 = screen modulo
	move.w	le_words(a0),d4
	add.w	d4,d4
	sub.w	d1,d4				; d4 = image modulo

	ror.w	#4,d6				; shift to bits 12-15
	move.w	d6,d0
	or.w	#$0fca,d0			; A = mask, B = image, C = screen: D = A ? B : C
	mulu	#PLANES*64,d3			; every plane of every line, as one tall blit
	add.w	d5,d3				; d3 = BLTSIZE

	move.l	a1,(a4)+
	move.w	d2,(a4)+
	move.w	d3,(a4)+

	WAITBLIT
	move.w	d0,BLTCON0(a6)
	move.w	d6,BLTCON1(a6)
	move.w	#$ffff,BLTAFWM(a6)
	move.w	d7,BLTALWM(a6)
	move.l	a1,BLTCPTH(a6)
	move.l	a2,BLTBPTH(a6)
	move.l	a3,BLTAPTH(a6)
	move.l	a1,BLTDPTH(a6)
	move.w	d2,BLTCMOD(a6)
	move.w	d4,BLTBMOD(a6)
	move.w	d4,BLTAMOD(a6)
	move.w	d2,BLTDMOD(a6)
	move.w	d3,BLTSIZE(a6)
.nothing:
	rts

; the same for an image without holes, which has no mask: le_mask is 0. The blitter's channel A only holds a word of ones, and its first and last word masks are the image's two edges, so there are
; three words to move for each word of the picture, not four
to_here:
	rept	16
	dc.w	($ffff<<(15-REPTN))&$ffff
	endr
draw_solid:
	tst.w	d1
	bpl.s	.top_done
	add.w	d1,d3
	ble	.nothing
	neg.w	d1
	mulu	le_rowbytes(a0),d1
	add.l	d1,a2
	moveq	#0,d1
.top_done:
	move.w	clip_bottom,d2
	sub.w	d1,d2
	ble	.nothing
	cmp.w	d2,d3
	ble.s	.bottom_done
	move.w	d2,d3
.bottom_done:
	moveq	#15,d6
	and.w	d0,d6				; d6 = shift
	asr.w	#4,d0				; d0 = word column
	moveq	#15,d5
	add.w	d6,d5
	add.w	le_width(a0),d5
	moveq	#15,d7
	and.w	d5,d7				; d7 = the last pixel's place in its word
	lsr.w	#4,d5				; d5 = words to blit
	add.w	d7,d7
	move.w	to_here(pc,d7.w),d7		; and the pixels up to it
	moveq	#-1,d4
	lsr.w	d6,d4				; d4 = the pixels from the first on, in its word
	move.w	#-GUARD_WORDS,d2
	sub.w	d0,d2
	ble.s	.left_done
	sub.w	d2,d5
	ble	.nothing
	moveq	#-GUARD_WORDS,d0
	add.w	d2,d2
	add.w	d2,a2
	moveq	#-1,d4
.left_done:
	moveq	#SCREEN_WORDS,d2
	sub.w	d0,d2
	ble	.nothing
	cmp.w	d2,d5
	ble.s	.right_done
	move.w	d2,d5
	moveq	#-1,d7
.right_done:
	mulu	#SCREEN_ROW,d1
	add.l	d1,a1
	add.w	d0,d0
	lea	ROW_LEFT(a1,d0.w),a1
	mulu	#PLANES*64,d3
	add.w	d5,d3				; d3 = BLTSIZE
	add.w	d5,d5				; d5 = bytes blitted per row
	move.w	#PLANE_ROW,d2
	sub.w	d5,d2				; d2 = screen modulo
	move.w	le_words(a0),d1
	add.w	d1,d1
	sub.w	d5,d1				; d1 = image modulo
	ror.w	#4,d6
	move.l	a1,(a4)+
	move.w	d2,(a4)+
	move.w	d3,(a4)+
	WAITBLIT
	move.w	#$07ca,BLTCON0(a6)		; as for the others, without A
	move.w	d6,BLTCON1(a6)
	move.w	#$ffff,BLTADAT(a6)
	move.w	d4,BLTAFWM(a6)
	move.w	d7,BLTALWM(a6)
	move.l	a1,BLTCPTH(a6)
	move.l	a2,BLTBPTH(a6)
	move.l	a1,BLTDPTH(a6)
	move.w	d2,BLTCMOD(a6)
	move.w	d1,BLTBMOD(a6)
	move.w	d2,BLTDMOD(a6)
	move.w	d3,BLTSIZE(a6)
.nothing:
	rts

; The same image, but exactly as large as it should be at its distance. Images come in steps, and a large one shares its picture with the steps after it, so it would grow in jumps. So it is cut into tiles, up to
; three across and two or four down, and each is put where it belongs. Down the screen each row of tiles leaves out its last lines. Across, a tile covers the end of the one to its left. The outer ones keep to the edges,
; so the outline is always right, and what is lost inside is a few pixels at each joint. It is still cut at whole words only, so there is one more word to blit for each tile, and less of everything else.
; in: as draw_image, and d2.w = the scale it should have, * 16384. out: a4 moved on by one rectangle for all of it. Changes d0-d7/a1-a3
SHRINK	macro					; \1 = \1 * d2 / 32768
	muls	d2,\1
	add.l	\1,\1
	swap	\1
	endm
TILES_LOW	equ	40				; lines: lower than this it is cut into two rows, not four
draw_tiled:
	move.w	le_tiled(a0),d3
	cmp.w	d3,d2
	bge	draw_image			; as large as it is, or more
	tst.l	le_mask(a0)
	beq	draw_image
	move.l	a5,-(sp)
	and.l	#$ffff,d2
	moveq	#15,d4
	lsl.l	d4,d2
	divu	d3,d2				; d2 = how much of its size, * 32768
	move.w	d2,tile_ratio
	move.l	a1,a5				; a5 = screen

	move.w	le_hotx(a0),d3			; its left and right edges now
	move.w	le_width(a0),d4
	sub.w	d3,d4
	add.w	d3,d0
	SHRINK	d3
	SHRINK	d4
	add.w	d0,d4
	sub.w	d3,d0
	move.w	d0,tile_left
	move.w	d4,tile_right
	move.w	le_hoty(a0),d3			; and top and bottom
	move.w	le_height(a0),d7
	sub.w	d3,d7
	add.w	d3,d1
	SHRINK	d3
	SHRINK	d7
	add.w	d1,d7
	sub.w	d3,d1				; d1 = top
	sub.w	d1,d7				; d7 = height

; the rows of tiles that can be seen: bytes from the start of the image and from that of the screen, and the lines' part of BLTSIZE. After the last: -1
	moveq	#1,d5				; two, or four if there is time
	tst.b	tiles_fine
	beq.s	.two
	cmp.w	#TILES_LOW,d7
	blt.s	.two
	moveq	#2,d5
.two:
	moveq	#1,d6
	lsl.w	d5,d6				; d6 = how many are still to come
	lea	tile_rows(pc),a2
	clr.w	tile_lines
	sub.l	a1,a1				; a1 = lines before this row * rows: in the image,
	sub.l	a3,a3				; and a3 = on the screen
.row:
	move.w	a3,d2
	lsr.w	d5,d2				; d2 = its first line now,
	add.w	d7,a3
	move.w	a3,d0
	lsr.w	d5,d0
	sub.w	d2,d0				; d0 = its lines,
	move.w	a1,d3
	lsr.w	d5,d3				; d3 = the first of them in the image
	add.w	le_height(a0),a1
	cmp.w	#1,d6
	bne.s	.not_last
	move.w	le_height(a0),d3		; (the last row ends where the image does)
	sub.w	d0,d3
.not_last:
	add.w	d1,d2
	bpl.s	.top_done
	add.w	d2,d0
	sub.w	d2,d3
	moveq	#0,d2
.top_done:
	move.w	clip_bottom(pc),d4
	sub.w	d2,d4				; lines left
	cmp.w	d4,d0
	ble.s	.bottom_done
	move.w	d4,d0
.bottom_done:
	tst.w	d0
	ble.s	.unseen
	tst.w	tile_lines
	bne.s	.not_first
	move.w	d2,tile_top
.not_first:
	add.w	d0,tile_lines
	mulu	le_rowbytes(a0),d3
	move.w	d3,(a2)+
	mulu	#SCREEN_ROW,d2
	move.w	d2,(a2)+
	mulu	#PLANES*64,d0
	move.w	d0,(a2)+
.unseen:
	subq.w	#1,d6
	bne.s	.row
	move.w	#-1,(a2)
	tst.w	tile_lines
	beq	.nothing

; from left to right
	WAITBLIT
	move.w	#$ffff,BLTAFWM(a6)
	move.w	#SCREEN_WORDS,tile_first
	move.w	#-GUARD_WORDS,tile_end
	move.w	le_words(a0),d5
	subq.w	#1,d5
	beq.s	.only_one
	moveq	#0,d5
	move.w	le_words(a0),d5
	addq.w	#1,d5
	divu	#3,d5				; d5 = words of the outer ones
	move.w	d5,-(sp)
	moveq	#0,d4
	move.w	tile_left(pc),d0
	move.w	d5,d6
	lsl.w	#4,d6
	bsr	.tile
	move.w	(sp),d4				; the one between them
	move.w	le_words(a0),d5
	sub.w	d4,d5
	sub.w	d4,d5
	beq.s	.no_middle
	move.w	d4,d0
	add.w	d0,d0
	add.w	d5,d0
	lsl.w	#3,d0				; where its middle is
	move.w	tile_ratio(pc),d2
	SHRINK	d0
	move.w	d5,d6
	lsl.w	#4,d6
	move.w	d6,d2
	lsr.w	#1,d2
	sub.w	d2,d0
	add.w	tile_left(pc),d0
	bsr	.tile
.no_middle:
	move.w	(sp)+,d5
	move.w	le_words(a0),d4
	sub.w	d5,d4
	move.w	d4,d0
	lsl.w	#4,d0
	move.w	le_width(a0),d6
	sub.w	d0,d6
	move.w	tile_right(pc),d0
	sub.w	d6,d0
	bsr.s	.tile
	bra.s	.all_drawn
.only_one:
	moveq	#0,d4
	moveq	#1,d5
	move.w	le_width(a0),d6
	move.w	tile_left(pc),d0
	add.w	tile_right(pc),d0
	sub.w	d6,d0
	asr.w	#1,d0
	bsr.s	.tile
.all_drawn:
	movem.w	tile_first(pc),d0-d1
	sub.w	d0,d1				; d1 = words from the first to the last
	ble.s	.nothing
	move.w	tile_top(pc),d2
	mulu	#SCREEN_ROW,d2
	add.l	d2,a5
	add.w	d0,d0
	lea	ROW_LEFT(a5,d0.w),a5
	move.l	a5,(a4)+
	move.w	#PLANE_ROW,d2
	sub.w	d1,d2
	sub.w	d1,d2
	move.w	d2,(a4)+
	move.w	tile_lines(pc),d2
	mulu	#PLANES*64,d2
	add.w	d1,d2
	move.w	d2,(a4)+
.nothing:
	move.l	(sp)+,a5
	rts

; a column of tiles. in: d0.w = x, d4.w = its first word in the image, d5.w = its words, d6.w = its width in pixels, a0, a5 = screen. Changes d0-d7/a1-a3
.tile:
	move.l	le_image(a0),a2
	move.l	le_mask(a0),a3
	add.w	d4,d4
	add.w	d4,a2
	add.w	d4,a3
	moveq	#15,d1
	and.w	d0,d1				; d1 = shift
	asr.w	#4,d0				; d0 = word column
	add.w	#15,d6
	add.w	d1,d6
	lsr.w	#4,d6				; d6 = words to blit
	moveq	#0,d7				; d7 = last word mask: as in draw_image
	cmp.w	d5,d6
	bgt.s	.extra_word
	moveq	#-1,d7
.extra_word:
	move.w	#-GUARD_WORDS,d2
	sub.w	d0,d2
	ble.s	.left_done
	sub.w	d2,d6
	ble	.off
	moveq	#-GUARD_WORDS,d0
	add.w	d2,d2
	add.w	d2,a2
	add.w	d2,a3
.left_done:
	moveq	#SCREEN_WORDS,d2
	sub.w	d0,d2
	ble	.off
	cmp.w	d2,d6
	ble.s	.right_done
	move.w	d2,d6
	moveq	#-1,d7
	lsl.w	d1,d7
.right_done:
	cmp.w	tile_first(pc),d0
	bge.s	.not_the_first
	move.w	d0,tile_first
.not_the_first:
	move.w	d0,d2
	add.w	d6,d2
	cmp.w	tile_end(pc),d2
	ble.s	.not_the_end
	move.w	d2,tile_end
.not_the_end:
	add.w	d0,d0
	lea	ROW_LEFT(a5,d0.w),a1
	move.w	#PLANE_ROW,d2
	sub.w	d6,d2
	sub.w	d6,d2				; d2 = screen modulo
	move.w	le_words(a0),d3
	sub.w	d6,d3
	add.w	d3,d3				; d3 = image modulo
	ror.w	#4,d1
	move.w	d1,d0
	or.w	#$0fca,d0
	WAITBLIT
	move.w	d0,BLTCON0(a6)
	move.w	d1,BLTCON1(a6)
	move.w	d7,BLTALWM(a6)
	move.w	d2,BLTCMOD(a6)
	move.w	d3,BLTBMOD(a6)
	move.w	d3,BLTAMOD(a6)
	move.w	d2,BLTDMOD(a6)
	move.l	a4,-(sp)
	lea	tile_rows(pc),a4
	moveq	#0,d0
	move.w	(a4)+,d0
.down:
	moveq	#0,d3
	move.w	(a4)+,d3
	move.w	(a4)+,d4
	add.w	d6,d4				; d4 = BLTSIZE
	add.l	a1,d3				; d3 = place on the screen
	move.l	a2,d1
	add.l	d0,d1				; d1 = image
	add.l	a3,d0				; d0 = mask
	WAITBLIT
	move.l	d3,BLTCPTH(a6)
	move.l	d1,BLTBPTH(a6)
	move.l	d0,BLTAPTH(a6)
	move.l	d3,BLTDPTH(a6)
	move.w	d4,BLTSIZE(a6)
	moveq	#0,d0
	move.w	(a4)+,d0
	bpl.s	.down
	move.l	(sp)+,a4
.off:
	rts
tile_ratio:	dc.w	0
tile_left:	dc.w	0
tile_right:	dc.w	0
tile_top:	dc.w	0
tile_lines:	dc.w	0
tile_first:	dc.w	0				; the words that something was drawn in: from this one
tile_end:	dc.w	0				; to before this one
tile_rows:	ds.w	3*4+1
tiles_on:	dc.b	1				; 0: no time for tiles now, a game may say. draw_objects draws single pictures then
tiles_fine:	dc.b	0				; not 0: four rows of them, not two

clip_bottom:	dc.w	SCREEN_H		; nothing is drawn from this line down

; clear everything drawn in a buffer the last time it was used. This only starts the first blit: the interrupt that comes as each
; one finishes starts the next, so the CPU can do other work meanwhile. wait_for_clear waits for the last.
; in:	a4 = the buffer's clear list, a6 = CUSTOM. Changes d0
start_clear:
	WAITBLIT
	move.w	#$4000,INTENA(a6)		; no interrupts: the vertical blank's would take the last image's blit for one of these, and
						; start one as well
	move.l	#$01000000,BLTCON0(a6)		; D only, all zero
	move.l	a4,clear_at
	st	clearing
	move.w	#$0040,INTREQ(a6)
	move.w	#$8040,INTENA(a6)
	bsr.s	clear_step
	move.w	#$c000,INTENA(a6)
	rts
; start the next blit, or finish. Called by the interrupt. in: a6 = CUSTOM. Changes d0/a0
clear_step:
	WAITBLIT				; the interrupt is requested a moment before the last word is written, and the vertical
						; blank's may be looking just then
	move.l	clear_at(pc),a0
	move.l	(a0)+,BLTDPTH(a6)
	move.w	(a0)+,BLTDMOD(a6)
	move.w	(a0)+,d0
	beq.s	.finished
	move.l	a0,clear_at
	move.w	d0,BLTSIZE(a6)
	rts
.finished:
	move.w	#$0040,INTENA(a6)
	sf	clearing
	rts

wait_for_clear:
	tst.b	clearing
	bne.s	wait_for_clear
	rts

clear_at:	dc.l	0
clearing:	dc.b	0
	even
