; disk_write.s - writing one track while the game goes on: for high scores
;
; Only sector 0 has something in it, 512 bytes, and the other ten are empty. The track is made in DISK_BUFFER, a sector a call, and written in one turn of the disk by the hardware.
; It has the ordinary format, so disk.s reads it back, and that is how to find out whether it is right. The gap before the first sector is so long that the end of what is written
; goes over the start of it, however fast the drive turns.
;
; A game has this if it sets DISK_WRITES. It should be sure that the disk is its own first, as a player may have changed it.
; Use tracks below 80 only: the others need precompensation.

DSK_GAP		equ	800				; bytes before the first sector,
DSK_TAIL	equ	32				; and after the last: the hardware loses the last bits
DSK_SECTOR	equ	1088

; one long of data bits, d0, with its clock bits: a 1 between two 0 data bits. Changes d0-d2
MFM_LONG	macro
	move.l	d0,d1
	lsr.l	#1,d1
	move.l	d0,d2
	add.l	d2,d2
	or.l	d2,d1
	btst	#0,-1(a0)			; the last bit before
	beq.s	.clear\@
	bset	#31,d1
.clear\@:
	not.l	d1
	and.l	d6,d1
	or.l	d1,d0
	move.l	d0,(a0)+
	endm
; d7 + 1 longs of 0. Changes d0-d2/d7
MFM_EMPTY	macro
.empty\@:
	moveq	#0,d0
	MFM_LONG
	dbra	d7,.empty\@
	endm

; start writing. in: d0.w = track, a0 = 512 bytes, which must stay there. disk_state is 0 when it is over, and disk_failed not 0 if there was nothing to be done. a6 = CUSTOM. Changes d0-d1
disk_save:
	move.l	a0,save_from
	moveq	#1,d1
	bsr	disk_load			; the motor, and where to go
	st	disk_writing
	sf	disk_failed
	clr.w	save_sector
	move.w	#disk_encode-disk_states,disk_state
	rts

; the same for reading one sector, the first of a track, into 512 bytes. Look at disk_tries to give up
disk_load_sector:
	moveq	#1,d1
	bsr	disk_load
	move.w	#$7fe,disk_sectors		; as if the others had been read
	rts

disk_encode:
	move.l	#$55555555,d5
	move.l	#$aaaaaaaa,d6
	moveq	#0,d3
	move.w	save_sector(pc),d3
	bne.s	.not_first
	lea	DISK_BUFFER,a0
	moveq	#DSK_GAP/16-1,d0
.gap:
	rept	4
	move.l	d6,(a0)+
	endr
	dbra	d0,.gap
.not_first:
	move.w	d3,d0
	mulu	#DSK_SECTOR,d0
	add.l	#DISK_BUFFER+DSK_GAP,d0
	move.l	d0,a0
	moveq	#0,d0
	MFM_LONG
	move.l	#$44894489,(a0)+
	move.l	#$ff000000,d4			; $ff, track, sector, sectors to the gap
	move.w	d3,d4
	lsl.w	#8,d4
	add.w	#11,d4
	sub.w	d3,d4
	move.w	disk_track(pc),d0
	swap	d4
	move.b	d0,d4
	swap	d4
	move.l	d4,d0				; odd bits first, then even ones
	lsr.l	#1,d0
	and.l	d5,d0
	move.l	d0,d3
	MFM_LONG
	move.l	d4,d0
	and.l	d5,d0
	eor.l	d0,d3				; d3 = sum
	MFM_LONG
	moveq	#8+1-1,d7			; no label; and the odd bits of the sum, which are always 0
	MFM_EMPTY
	move.l	d3,d0
	MFM_LONG
	tst.w	save_sector
	beq.s	.with_data
	move.w	#2+256-1,d7			; an empty one, and its sum
	MFM_EMPTY
	bra	.done
.with_data:
	move.l	save_from(pc),a1
	moveq	#0,d3
	moveq	#128-1,d7
.sum:
	move.l	(a1)+,d0
	move.l	d0,d1
	lsr.l	#1,d1
	eor.l	d1,d3
	eor.l	d0,d3
	dbra	d7,.sum
	and.l	d5,d3
	moveq	#0,d0
	MFM_LONG
	move.l	d3,d0
	MFM_LONG
	move.l	save_from(pc),a1
	moveq	#128-1,d7
.odd:
	move.l	(a1)+,d0
	lsr.l	#1,d0
	and.l	d5,d0
	MFM_LONG
	dbra	d7,.odd
	move.l	save_from(pc),a1
	moveq	#128-1,d7
.even:
	move.l	(a1)+,d0
	and.l	d5,d0
	MFM_LONG
	dbra	d7,.even
.done:
	addq.w	#1,save_sector
	cmp.w	#11,save_sector
	bne.s	.more
	moveq	#DSK_TAIL/4-1,d7
	MFM_EMPTY
	move.w	#disk_seek-disk_states,disk_state
.more:
	rts

; the head is there: disk.s comes here instead of reading
disk_write_track:
	btst	#3,CIAA_PRA			; 0: it may not be written on
	beq	disk_write_failed
	move.w	#$0002,INTREQ(a6)
	move.w	#$4000,DSKLEN(a6)
	move.w	#$8010,DMACON(a6)
	move.w	#$7f00,ADKCON(a6)
	move.w	#$9100,ADKCON(a6)		; MFM, no precompensation
	move.l	#DISK_BUFFER,DSKPTH(a6)
	move.w	#$c000|DISK_WORDS,DSKLEN(a6)
	move.w	#$c000|DISK_WORDS,DSKLEN(a6)
	move.w	#PATIENCE,disk_wait
	move.w	#disk_written-disk_states,disk_state
	rts
disk_written:
	btst	#1,INTREQR+1(a6)
	bne.s	.written
	subq.w	#1,disk_wait
	bgt.s	.wait
	bra	disk_write_failed
.written:
	move.w	#$4000,DSKLEN(a6)
	move.w	#$0002,INTREQ(a6)
	move.w	#2,disk_wait			; the last bits are still on their way: the head stays where it is
	move.w	#disk_write_over-disk_states,disk_state
.wait:
	rts
disk_write_over:
	subq.w	#1,disk_wait
	bgt.s	.wait
	bra	disk_stop
.wait:
	rts
disk_write_failed:
	move.w	#$4000,DSKLEN(a6)
	st	disk_failed
	bra	disk_stop

save_from:	dc.l	0
save_sector:	dc.w	0				; the next to make
disk_failed:	dc.b	0
	even
