; startup.s - where the boot block starts the game: supervisor mode, all interrupts and DMA off, nothing else running
;
; The game has all the memory from $400 up, and some of its code and tables may be in memory of another kind (unpack_boot.s), except that the stack starts at the top of the first 512K. Nothing of
; Kickstart may be called: it is gone.

STACK		equ	$80000

program_entry:
	bra.w	startup

; written by unpack_boot.s. Must stay 4 bytes from the start
boot_info:
boot_drive:	dc.l	0			; 0 to 3
chip_memory:	dc.l	0			; bytes. (Its first byte is processor for a moment)
other_memory:	dc.l	0,0			; the largest piece of any other kind: address, bytes. 0 if none
spare_chip:	dc.l	0,0			; chip memory that nothing is in: address, bytes. 0 on a machine with 512K and no more

other_sizes:	dc.l	0,0			; bytes of slow memory ($C00000 to $DFFFFF) and of fast, as Kickstart found them: only to be shown

processor:	dc.b	0			; exec's AttnFlags: bit 0: at least a 68010, 1: 68020, 2: 68030, 3: 68040, 7: 68060
aga:		dc.b	0			; not 0: it has the AGA chips
machine_time:	dc.w	0			; the smaller, the faster: see below
FAST_MACHINE	equ	75			; faster than this: about 1.7 times an A500

startup:
	lea	STACK,sp

; put the exception vectors back at 0 on a 68010 or better, and on a 68020 or 68030 empty and start the instruction
; cache, which may hold what was in memory before the game was loaded. A 68000 finds movec illegal, and goes on at .older
	lea	.older(pc),a0
	move.l	a0,$10.w
	moveq	#0,d0
	dc.w	$4e7b,$0801			; movec d0,vbr
	move.l	a0,$10.w			; for a 68010, which has no cache: now that vectors are at 0
	move.w	#$0809,d0			; clear both, instruction cache on, data cache off
	dc.w	$4e7b,$0002			; movec d0,cacr
.older:
	lea	STACK,sp			; drop the exception frame, if there was one

	lea	CUSTOM,a6
	move.w	#$7fff,INTENA(a6)
	move.w	#$7fff,INTREQ(a6)
	move.w	#$7fff,INTREQ(a6)		; twice, for a fast processor
	move.w	#$7fff,DMACON(a6)

; how fast is this machine? Lines on the screen that it takes to do the same work: about 125 on an A500
	lea	other_memory(pc),a0
	moveq	#20,d0
.top:
	btst	#0,VPOSR+1(a6)			; line 20, and not 276
	bne.s	.top
	cmp.b	VHPOSR(a6),d0
	bne.s	.top
	move.w	#700-1,d1
.work:
	move.l	(a0),d2
	add.l	d2,d3
	mulu	d1,d2
	dbra	d1,.work
	moveq	#0,d1
	move.b	VHPOSR(a6),d1
	sub.w	d0,d1
	bpl.s	.this_frame
	add.w	#256,d1				; (the end of the screen is not far beyond, and this is not fast anyway)
.this_frame:
	move.w	d1,machine_time
	move.b	chip_memory(pc),d0
	move.b	d0,processor
	clr.b	chip_memory
	moveq	#32-1,d1			; the chips say what they are; older ones say nothing, and what is read then is anything
.chips:
	move.w	LISAID(a6),d0
	cmp.b	#$f8,d0
	bne.s	.not_aga
	dbra	d1,.chips
	st	aga
.not_aga:
	move.w	#$2000,sr			; let interrupts in, once display_on allows one
	bra	run_game
