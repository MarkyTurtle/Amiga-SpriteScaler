; unpack.s - LZ4 blocks, a part at a time
;
; engine/tools/pack.py makes them. All of it is in bytes: a token with two lengths, bytes to copy from there, then how far back in what is already
; unpacked the next bytes are found. In a run of any kind it can stop, and go on in the next call. What is packed may be at the end of the memory that
; it is unpacked to, if pack.py has made sure that it is never overtaken.
;
; Used by the games for what they load, and by unpack_boot.s for the game itself. engine/tests/test_unpack.py runs it on an emulated 68000.

; in: a0 = packed, a1 = to, d0.l = length unpacked. Changes nothing
unpack_start:
	movem.l	a0-a2,-(sp)
	lea	unpack_state(pc),a2
	clr.l	(a2)+
	clr.l	(a2)+
	move.l	#-1,(a2)+
	move.l	a0,(a2)+
	move.l	a1,(a2)+
	clr.l	(a2)+
	add.l	d0,a1
	move.l	a1,(a2)
	movem.l	(sp)+,a0-a2
	rts

; up to d7.l bytes more. out: d0.l = bytes still to do; 0: finished. Changes d0-d7/a0-a4
unpack_some:
	lea	unpack_state(pc),a4
	movem.l	(a4),d1-d3/a0-a3		; a0 = packed, a1 = to, a2 = what a match is copied from, a3 = end, d1 = bytes left to copy from a0, d2 = then from a2, d3 = second length in the token, -1 once it has been read
	moveq	#15,d5
	moveq	#-1,d6
.literals:
	tst.l	d1
	beq.s	.literals_done
	move.l	d1,d0
	cmp.l	d7,d0
	bls.s	.all_literals
	move.l	d7,d0
.all_literals:
	sub.l	d0,d1
	sub.l	d0,d7
	move.w	d0,d4				; 16 at a time, the odd ones first
	neg.w	d4
	and.w	d5,d4
	add.w	d4,d4
	add.l	d5,d0
	lsr.l	#4,d0
	subq.w	#1,d0
	jmp	.copy_literals(pc,d4.w)
.copy_literals:
	rept	16
	move.b	(a0)+,(a1)+
	endr
	dbra	d0,.copy_literals
	tst.l	d7
	beq	.stop
.literals_done:
	cmp.l	a3,a1				; the last of a block has no match
	bcc	.stop
	tst.l	d3
	bmi.s	.match
	moveq	#0,d0				; how far back: low byte first
	move.b	1(a0),d0
	lsl.w	#8,d0
	move.b	(a0),d0
	addq.l	#2,a0
	move.l	a1,a2
	sub.l	d0,a2
	move.l	d3,d2
	cmp.w	d5,d2
	bne.s	.short
.more_match:
	moveq	#0,d0
	move.b	(a0)+,d0
	add.l	d0,d2
	addq.b	#1,d0
	beq.s	.more_match
.short:
	addq.l	#4,d2
	move.l	d6,d3				; (it has been read)
.match:
	tst.l	d2
	beq.s	.token
	move.l	d2,d0
	cmp.l	d7,d0
	bls.s	.all_match
	move.l	d7,d0
.all_match:
	sub.l	d0,d2
	sub.l	d0,d7
	move.w	d0,d4
	neg.w	d4
	and.w	d5,d4
	add.w	d4,d4
	add.l	d5,d0
	lsr.l	#4,d0
	subq.w	#1,d0
	jmp	.copy_match(pc,d4.w)
.copy_match:
	rept	16
	move.b	(a2)+,(a1)+
	endr
	dbra	d0,.copy_match
	tst.l	d7
	beq.s	.stop
.token:
	cmp.l	a3,a1
	bcc.s	.stop
	moveq	#0,d1
	move.b	(a0)+,d1
	move.w	d1,d3
	and.l	d5,d3
	lsr.w	#4,d1
	cmp.w	d5,d1
	bne	.literals
.more_literals:
	moveq	#0,d0
	move.b	(a0)+,d0
	add.l	d0,d1
	addq.b	#1,d0
	beq.s	.more_literals
	bra	.literals
.stop:
	movem.l	d1-d3/a0-a3,(a4)
	move.l	a3,d0
	sub.l	a1,d0
	rts
unpack_state:	dcb.l	7,0				; d1-d3 and a0-a3, as above
