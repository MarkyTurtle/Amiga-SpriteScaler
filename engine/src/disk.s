; disk.s - loading from the disk while the game goes on
;
; The disk hardware reads a whole track at a time into DISK_BUFFER without the CPU. It is decoded three sectors a call, so that no
; frame has much to do. A track takes about 16 frames in all: 350 bytes a frame, or 90K in five seconds.
;
; The disk has the ordinary format, 11 sectors of 512 bytes a track. A track that cannot be read is tried again for ever: what is waiting for
; it has to do without until then. The buffer is where the boot block's was, above the game and below the stack.
;
; engine/tests/test_disk.py runs these routines on an emulated 68000 with a model of the drive.

CIAA_PRA	equ	$bfe001				; bit 4: 0 = the head is at track 0
CIAB_PRB	equ	$bfd100				; motor, drives 3 to 0, side, direction, step: all work when 0
DSKPTH		equ	$020
DSKLEN		equ	$024
DSKSYNC		equ	$07e
ADKCON		equ	$09e
DISK_BUFFER	equ	$7c800
DISK_WORDS	equ	$1900				; once round, and a sector more: reading starts anywhere
SECTORS_A_CALL	equ	3
SPIN_UP		equ	28				; calls: half a second, even if a few come early because two screens are ready
SETTLE		equ	2
PATIENCE	equ	40				; for a track that never comes

; start loading. in: d0.w = first track, d1.w = how many, a0 = where to. What was being loaded is given up. a6 = CUSTOM. Changes d0-d1
disk_load:
	move.w	#$4000,DSKLEN(a6)
	move.w	d0,disk_track
	move.w	d1,disk_left
	move.l	a0,disk_to
	clr.w	disk_done
	clr.w	disk_sectors
	clr.w	disk_tries
	sf	disk_writing
	bsr	disk_select
	tst.b	disk_spinning
	bne.s	.turning
	st	disk_spinning
	move.w	#SPIN_UP,disk_wait
	bra.s	.go
.turning:
	cmp.w	#SETTLE,disk_wait		; (it may have only just been turned on)
	bge.s	.go
	move.w	#SETTLE,disk_wait
.go:
	move.w	#disk_seek-disk_states,disk_state
	rts

; the motor is turned on when a drive is selected, so none may be for a moment. Changes d0-d1
disk_select:
	move.b	#$7f,CIAB_PRB
	move.l	boot_drive,d1
	addq.w	#3,d1
	moveq	#$7f,d0
	bclr	d1,d0
	move.b	d0,CIAB_PRB
	move.b	d0,disk_port
	rts

; one step of whatever there is to do. Call it once a frame. a6 = CUSTOM. Changes d0-d7/a0-a3
disk_service:
	move.w	disk_state,d0
	jmp	disk_states(pc,d0.w)
disk_states:
	bra.w	disk_idle

; wait, then move the head by one cylinder a call
disk_seek:
	subq.w	#1,disk_wait
	bgt.s	.wait
	move.w	disk_track,d1
	lsr.w	#1,d1				; d1 = cylinder
	move.b	disk_port,d0
	move.w	disk_head,d2
	bpl.s	.known
	btst	#4,CIAA_PRA			; not known: go outwards until the head is at track 0
	beq.s	.at_0
	moveq	#-1,d2
	bra.s	.out
.at_0:
	moveq	#0,d2
	move.w	d2,disk_head
.known:
	cmp.w	d1,d2
	beq.s	.there
	bgt.s	.out_1
	addq.w	#1,d2
	bclr	#1,d0				; inwards
	bra.s	.step
.out_1:
	subq.w	#1,d2
.out:
	bset	#1,d0
.step:
	move.w	d2,disk_head
	bclr	#2,d0
	bset	#0,d0
	move.b	d0,CIAB_PRB
	bclr	#0,d0
	move.b	d0,CIAB_PRB
	nop
	nop
	bset	#0,d0
	move.b	d0,CIAB_PRB
	move.b	d0,disk_port
	move.w	#SETTLE+1,disk_settle
	move.w	#1,disk_wait
.wait:
	rts
.there:
	bset	#2,d0				; side 0
	btst	#0,disk_track+1
	beq.s	.side
	bclr	#2,d0
.side:
	move.b	d0,CIAB_PRB
	move.b	d0,disk_port
	subq.w	#1,disk_settle
	bgt.s	.wait
	ifd	DISK_WRITES
	tst.b	disk_writing
	bne	disk_write_track
	endc

; read a track. The hardware waits for a sync mark by itself
	move.w	#$0002,INTREQ(a6)
	move.w	#$4000,DSKLEN(a6)
	move.w	#$8010,DMACON(a6)
	move.w	#$7f00,ADKCON(a6)
	move.w	#$9500,ADKCON(a6)
	move.w	#$4489,DSKSYNC(a6)
	move.l	#DISK_BUFFER,DSKPTH(a6)
	move.w	#$8000|DISK_WORDS,DSKLEN(a6)
	move.w	#$8000|DISK_WORDS,DSKLEN(a6)
	move.w	#PATIENCE,disk_wait
	move.w	#disk_reading-disk_states,disk_state
	rts

disk_idle:
	rts

disk_reading:
	btst	#1,INTREQR+1(a6)
	bne.s	.read
	subq.w	#1,disk_wait
	bgt	disk_idle
	move.w	#$4000,DSKLEN(a6)		; nothing came. Perhaps the head is not where it should be
	move.w	#-1,disk_head
	bra	disk_again
.read:
	move.w	#$4000,DSKLEN(a6)
	move.w	#$0002,INTREQ(a6)
	move.l	#DISK_BUFFER,disk_at
	move.w	#disk_decode-disk_states,disk_state
	rts

disk_decode:
	move.l	disk_at,a0
	moveq	#SECTORS_A_CALL-1,d7
	move.l	#$55555555,d5
	move.w	#$4489,d6
.sector:
	lea	DISK_BUFFER+DISK_WORDS*2-1088,a2
.skip:
	cmp.w	(a0)+,d6			; past what is left of the sync marks
	beq.s	.skip
	subq.l	#2,a0
	cmp.l	a2,a0
	bhi	.no_more
	move.l	a0,a1				; the header: is it the right track, and in order?
	moveq	#0,d3
	moveq	#10-1,d0
.header_sum:
	move.l	(a1)+,d1
	eor.l	d1,d3
	dbra	d0,.header_sum
	and.l	d5,d3
	movem.l	(a0),d0-d1
	and.l	d5,d0
	and.l	d5,d1
	add.l	d0,d0
	or.l	d1,d0				; d0 = $ff, track, sector, sectors to the gap
	movem.l	(a1)+,d1-d2
	and.l	d5,d1
	and.l	d5,d2
	add.l	d1,d1
	or.l	d2,d1
	cmp.l	d1,d3
	bne	.next_sync
	move.l	d0,d1
	swap	d1
	cmp.b	disk_track+1,d1
	bne	.wrong_track
	lsr.w	#8,d0				; d0 = sector
	cmp.w	#11,d0
	bcc	.next_sync
	move.w	disk_sectors,d1
	btst	d0,d1
	bne	.have_it
	move.w	d0,d4				; d4 = sector
	move.l	(a1)+,d2
	and.l	d5,d2
	add.l	d2,d2
	move.l	(a1)+,d1
	and.l	d5,d1
	or.l	d1,d2				; d2 = the sum it should have
	moveq	#9,d1
	lsl.w	d1,d0
	ext.l	d0
	move.l	disk_to,a2
	add.l	d0,a2
	moveq	#0,d3
	moveq	#128/4-1,d0
	swap	d7
	move.w	d0,d7
.longs:
	rept	4
	move.l	(a1)+,d0
	move.l	512-4(a1),d1
	eor.l	d0,d3
	eor.l	d1,d3
	and.l	d5,d0
	and.l	d5,d1
	add.l	d0,d0
	or.l	d1,d0
	move.l	d0,(a2)+
	endr
	dbra	d7,.longs
	swap	d7
	and.l	d5,d3
	cmp.l	d2,d3
	bne.s	.next_sync
	move.w	disk_sectors,d1
	bset	d4,d1
	move.w	d1,disk_sectors
	cmp.w	#$7ff,d1
	beq.s	.track_done
.have_it:
	lea	56+1024(a0),a0
.next_sync:					; find the next mark
	lea	DISK_BUFFER+DISK_WORDS*2-1088,a2
.search:
	cmp.l	a2,a0
	bhi.s	.no_more
	cmp.w	(a0)+,d6
	bne.s	.search
	dbra	d7,.sector
	move.l	a0,disk_at
	rts
.wrong_track:
	move.w	#-1,disk_head			; look for track 0 and count again
.no_more:					; and some sectors still missing: read it again
	bra	disk_again
.track_done:
	clr.w	disk_sectors
	addq.w	#1,disk_done
	addq.w	#1,disk_track
	add.l	#11*512,disk_to
	subq.w	#1,disk_left
	bgt	disk_next
; the motor off. Also to give up. Changes d0
disk_stop:
	clr.w	disk_state
	sf	disk_spinning			; finished: motor off
	move.b	#$ff,CIAB_PRB
	move.b	disk_port,d0
	bset	#7,d0
	move.b	d0,CIAB_PRB
	move.b	#$ff,CIAB_PRB
	rts

; to the track in disk_track, and read it
disk_again:
	addq.w	#1,disk_tries
disk_next:
	move.w	#1,disk_wait
	move.w	#SETTLE,disk_settle
	move.w	#disk_seek-disk_states,disk_state
	rts

disk_tries:	dc.w	0				; that came to nothing, since loading started
disk_state:	dc.w	0				; 0: nothing to do
disk_track:	dc.w	0				; the one being loaded,
disk_left:	dc.w	0				; and how many there are from it on
disk_done:	dc.w	0				; tracks loaded so far
disk_to:	dc.l	0
disk_at:	dc.l	0				; in the buffer
disk_sectors:	dc.w	0				; a bit for each that has been decoded
disk_wait:	dc.w	0
disk_settle:	dc.w	0
disk_head:	dc.w	-1				; cylinder, or -1 if not known
disk_port:	dc.b	$ff
disk_spinning:	dc.b	0
disk_writing:	dc.b	0				; see disk_write.s
	even
