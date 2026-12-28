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
chip_memory:	dc.l	0			; bytes
other_memory:	dc.l	0,0			; the largest piece of any other kind: address, bytes. 0 if none
spare_chip:	dc.l	0,0			; chip memory that nothing is in: address, bytes. 0 on a machine with 512K and no more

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
	move.w	#$2000,sr			; let interrupts in, once display_on allows one
	bra	run_game
