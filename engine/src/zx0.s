; zx0.s - ZX0, a part at a time. It packs about 15% smaller than unpack.s and takes about twice as long, so it is for what is loaded during the game
;
; engine/tools/pack.py makes it, with Emmanuel Marty's salvador. The format is Einar Saukas's: bits and bytes in one stream. After some bytes to copy comes either a match as far back as the last one (bit 0), or one with an
; offset of its own (1). After a match there are bytes (0), or another with an offset (1). Lengths are written with every second bit saying whether it goes on. The bits of a byte are taken as in Emmanuel Marty's unzx0_68000.s.
;
; Same calls as unpack.s: it can stop at any byte, and go on in the next call. engine/tests/test_unpack.py runs both.

; in: a0 = packed, a1 = to, d0.l = length unpacked. Changes nothing
unpack_start:
	movem.l	d1/a2,-(sp)
	lea	unpack_state(pc),a2
	clr.l	(a2)+				; nothing left to copy, of a match: so the next bit
	move.l	#1<<8,(a2)+			; in the middle of nothing: read a length first
	moveq	#-1,d1
	move.l	d1,(a2)+			; the last offset
	move.l	a0,(a2)+
	move.l	a1,(a2)+
	move.l	a1,(a2)+
	move.l	a1,d1
	add.l	d0,d1
	move.l	d1,(a2)
	movem.l	(sp)+,d1/a2
	rts

COPY_SOME	macro				; \1 = where from. d2.l bytes, but not more than d7. Changes d0/d4. Z: d7 = 0
	move.l	d2,d0
	cmp.l	d7,d0
	bls.s	.all\@
	move.l	d7,d0
.all\@:
	sub.l	d0,d2
	sub.l	d0,d7
	move.w	d0,d4				; 16 at a time, the odd ones first
	neg.w	d4
	and.w	#15,d4
	add.w	d4,d4
	add.l	#15,d0
	lsr.l	#4,d0
	subq.w	#1,d0
	jmp	.copy\@(pc,d4.w)
.copy\@:
	rept	16
	move.b	(\1)+,(a1)+
	endr
	dbra	d0,.copy\@
	tst.l	d7
	endm

; up to d7.l bytes more. out: d0.l = bytes still to do; 0: finished. Changes d0-d7/a0-a4
unpack_some:
	lea	unpack_state(pc),a4
	movem.l	(a4),d2-d3/d5/a0-a3		; d2 = bytes left to copy, d3 = bits, and in the byte above what is being copied: 0 a match, 1 nothing yet, 2 bytes from here. d5 = offset, a0 = packed, a1 = to, a2 = the match, a3 = end
	move.w	d3,d6
	lsr.w	#8,d6
	and.w	#$ff,d3
	bne.s	.begun
	move.w	#$80,d3				; the very first: no bits yet
.begun:
	subq.w	#1,d6
	beq.s	.literals
	bpl.s	.more_literals

.more_match:
	tst.l	d2
	beq.s	.match_done
	COPY_SOME	a2
	beq	.stop_match
.match_done:
	cmp.l	a3,a1
	bcc	.stop_match
	add.b	d3,d3
	bne.s	.kind
	move.b	(a0)+,d3
	addx.b	d3,d3
.kind:
	bcs.s	.new_offset
.literals:
	moveq	#1,d0
	bsr	.length
	move.l	d0,d2
.more_literals:
	tst.l	d2
	beq.s	.literals_done
	COPY_SOME	a0
	beq	.stop_literals
.literals_done:
	cmp.l	a3,a1
	bcc	.stop_literals
	add.b	d3,d3
	bne.s	.which
	move.b	(a0)+,d3
	addx.b	d3,d3
.which:
	bcs.s	.new_offset
	moveq	#1,d0				; as far back as the last one
	bsr	.length
	bra.s	.match
.new_offset:
	moveq	#-2,d0
	bsr	.length
	addq.b	#1,d0
	move.w	d0,d5
	lsl.w	#8,d5
	moveq	#1,d0
	move.b	(a0)+,d5			; the low byte, with the first bit of the length
	asr.l	#1,d5				; (the upper half is always -1)
	bcs.s	.one
	bsr.s	.length_bit
.one:
	addq.l	#1,d0
.match:
	move.l	d0,d2
	move.l	a1,a2
	add.l	d5,a2
	bra	.more_match

; d0 = the number so far. As long as there is a 0 another bit of it follows. Changes d0/d3
.length:
	add.b	d3,d3
	bne.s	.go_on
	move.b	(a0)+,d3
	addx.b	d3,d3
.go_on:
	bcs.s	.length_known
.length_bit:
	add.b	d3,d3
	bne.s	.bit
	move.b	(a0)+,d3
	addx.b	d3,d3
.bit:
	addx.l	d0,d0
	bra.s	.length
.length_known:
	rts

.stop_literals:
	or.w	#2<<8,d3
.stop_match:
	movem.l	d2-d3/d5/a0-a3,(a4)
	move.l	a3,d0
	sub.l	a1,d0
	rts
unpack_state:	dcb.l	7,0
