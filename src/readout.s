; readout.s - two numbers at the top left: fiftieths of a second per update, and images drawn

; in: d0.w = fiftieths, d1.w = images, a1 = screen buffer. The blitter must have finished. Changes d0-d3/a0-a2
draw_readout:
	lea	GUARD_WORDS*2+SCREEN_ROW*4+1(a1),a1
	move.w	d1,-(sp)
	bsr.s	.digit
	moveq	#0,d1
	move.w	(sp)+,d1
	divu	#10,d1
	move.w	d1,d0
	addq.l	#1,a1
	bsr.s	.digit
	swap	d1
	move.w	d1,d0

; one digit, 8 x 7, in colour 15, or 9 for anything above 9. Moves a1 on
.digit:
	cmp.w	#9,d0
	bls.s	.one_digit
	moveq	#9,d0
.one_digit:
	lsl.w	#3,d0
	lea	digits(pc),a0
	add.w	d0,a0
	move.l	a1,a2
	moveq	#7-1,d3
.line:
	move.b	(a0)+,d0
	move.b	d0,(a2)
	move.b	d0,PLANE_ROW(a2)
	move.b	d0,PLANE_ROW*2(a2)
	move.b	d0,PLANE_ROW*3(a2)
	lea	SCREEN_ROW(a2),a2
	dbra	d3,.line
	addq.l	#1,a1
	rts

digits:
	dc.b	$3c,$66,$6e,$76,$66,$66,$3c,0
	dc.b	$18,$38,$18,$18,$18,$18,$7e,0
	dc.b	$3c,$66,$06,$1c,$30,$60,$7e,0
	dc.b	$3c,$66,$06,$1c,$06,$66,$3c,0
	dc.b	$0c,$1c,$3c,$6c,$7e,$0c,$0c,0
	dc.b	$7e,$60,$7c,$06,$06,$66,$3c,0
	dc.b	$3c,$60,$7c,$66,$66,$66,$3c,0
	dc.b	$7e,$06,$0c,$18,$18,$18,$18,0
	dc.b	$3c,$66,$66,$3c,$66,$66,$3c,0
	dc.b	$3c,$66,$66,$3e,$06,$0c,$38,0
	even
