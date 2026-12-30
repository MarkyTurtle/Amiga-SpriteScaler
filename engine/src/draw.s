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
	lea	GUARD_WORDS*2(a1,d0.w),a1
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
	lea	GUARD_WORDS*2(a1,d0.w),a1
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
; start the next blit, or finish. Called by the interrupt. Changes d0/a0/a6
clear_step:
	lea	CUSTOM,a6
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
