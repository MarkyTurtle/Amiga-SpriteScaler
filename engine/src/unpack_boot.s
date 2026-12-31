; unpack_boot.s - what the boot block starts: unpacks the game, and puts what need not be in chip memory somewhere else if it can
;
; engine/tools/link.py puts the packed game after this and fills in the parameters. It is loaded as high as possible below the boot block's loader, runs
; from any address, and is overwritten once the game runs.
;
; The game is assembled as three parts, one after another from its address: what the CPU alone uses (code, tables, variables), then what the custom chips
; read (images, sound, copper lists), then what is empty at first (screens and so on). If there is memory of another kind for the first part it moves
; there, and the chip memory where it would have been is spare. The addresses in it are changed to match: link.py lists where they are.

CUSTOM		equ	$dff000
PROBE		equ	$3f0				; an address that nothing uses
UPPER_CHIP	equ	$80000				; chip memory from here on is not used by anything else

ABOVE		equ	$7bf00				; between the game and the boot block's file table

	org	0
unpack_boot:
	bra.w	start_here
info:		ds.l	6				; from the boot block: drive, chip memory, largest piece of other memory and its size, how much slow memory in all, and fast
; from link.py
pr_address:	dc.l	0				; of the game,
pr_length:	dc.l	0				; and how long it is without the empty part, but with the list of addresses
pr_start:	dc.l	0				; where to start
pr_empty:	dc.l	0				; the empty part, which is also where the list is unpacked to,
pr_empty_size:	dc.l	0
pr_movable:	dc.l	0				; the length of the first part

start_here:
	lea	packed(pc),a0
	move.l	pr_address(pc),a1
	move.l	pr_length(pc),d0
	bsr	unpack_start
	moveq	#-1,d7
	lsr.l	#1,d7
	bsr	unpack_some

	move.l	pr_address(pc),a1		; tell the game about the machine
	move.l	a1,a5				; a5 = where the first part is
	lea	info(pc),a0
; how much chip memory is there really? Not every Kickstart says, and it is quickly found out. Above the last of it there is nothing, or the first of it again
	lea	UPPER_CHIP,a2
.more_chip:
	cmp.l	#$200000,a2
	bcc	.all_chip
	move.l	#$5aa5c33c,(PROBE).w
	move.l	#$a55a3cc3,PROBE(a2)
	cmp.l	#$5aa5c33c,(PROBE).w
	bne	.all_chip
	cmp.l	#$a55a3cc3,PROBE(a2)
	bne	.all_chip
	add.l	#$80000,a2
	bra	.more_chip
.all_chip:
	move.b	4(a0),d4			; (which processor)
	move.l	a2,4(a0)
	move.b	d4,4(a0)
; and can the other memory be written to?
	movem.l	8(a0),d2-d3
	tst.l	d3
	beq	.no_other
	move.l	d2,a2
	add.l	d3,a2
	bsr	.try
	bne	.not_memory
	move.l	d2,a2
	addq.l	#4,a2
	bsr	.try
	beq	.has_other
.not_memory:
	clr.l	8(a0)
	clr.l	12(a0)
	bra	.no_other
.try:
	move.l	#$5aa5c33c,-(a2)
	move.l	#$a55a3cc3,(PROBE).w
	cmp.l	#$5aa5c33c,(a2)
	rts
.has_other:
.no_other:
	movem.l	16(a0),d0-d1
	movem.l	d0-d1,28(a1)
	movem.l	(a0),d0-d3
	movem.l	d0-d3,4(a1)
	and.l	#$ffffff,d1
	moveq	#0,d4				; d4 = spare chip memory, d5 = its size
	moveq	#0,d5
	moveq	#0,d6				; d6 = how far the first part moves
	move.l	pr_movable(pc),d7
	addq.l	#7,d2
	and.w	#$fff8,d2
	subq.l	#8,d3
	cmp.l	d7,d3
	blt	.stays
	move.l	a1,d4
	move.l	d7,d5
	move.l	d2,d6
	sub.l	a1,d6
.stays:
	move.l	d1,d0				; more chip memory than that at the top?
	sub.l	#UPPER_CHIP,d0
	cmp.l	d5,d0
	ble	.not_upper
	move.l	#UPPER_CHIP,d4
	move.l	d0,d5
.not_upper:
	movem.l	d4-d5,20(a1)

	tst.l	d6
	beq	.moved
	move.l	a1,a0
	move.l	d2,a2
	move.l	d2,a5
	move.l	d7,d0
	lsr.l	#2,d0
.copy:
	move.l	(a0)+,(a2)+
	subq.l	#1,d0
	bne	.copy
	add.l	a1,d7				; d7 = end of the first part, where it was
	move.l	pr_empty(pc),a0			; the list: each is so many words after the one before. 0: three bytes follow, or it is the end
	move.l	a1,a2
.address:
	moveq	#0,d0
	move.b	(a0)+,d0
	bne	.near
	move.b	(a0)+,d0
	swap	d0
	move.b	(a0)+,d0
	lsl.w	#8,d0
	move.b	(a0)+,d0
	tst.l	d0
	beq	.moved
.near:
	add.l	d0,d0
	add.l	d0,a2
	move.l	a2,a3
	cmp.l	d7,a3
	bcc	.in_chip
	add.l	d6,a3
.in_chip:
	add.l	d6,(a3)
	bra	.address
.moved:
	move.l	pr_start(pc),a3
	cmp.l	pr_address(pc),a3
	bne	.start_known			; (for tests)
	add.l	d6,a3
.start_known:
	move.w	#$2700,sr			; if there was a picture while loading (loading.s), that is over
	lea	CUSTOM,a0
	move.w	#$7fff,$09a(a0)
	move.w	#$7fff,$09c(a0)
	move.w	#$7fff,$096(a0)
	clr.w	$180(a0)
	move.l	pr_empty(pc),a0
	move.l	pr_empty_size(pc),d0
	lsr.l	#2,d0
	moveq	#0,d1
	lea	.clear(pc),a1			; this is in the empty part itself, so the end of it runs elsewhere
	lea	ABOVE,a2
	moveq	#(.clear_end-.clear)/2-1,d2
.copy_clear:
	move.w	(a1)+,(a2)+
	dbra	d2,.copy_clear
	jmp	ABOVE
.clear:
	move.l	d1,(a0)+
	subq.l	#1,d0
	bne	.clear
	jmp	(a3)
.clear_end:

	include	"unpack.s"
	cnop	0,4
packed:
