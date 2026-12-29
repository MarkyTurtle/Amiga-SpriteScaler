; loading.s - a picture while the game loads
;
; The boot block loads this first and calls it (boot.s, flag bit 2). It puts the picture into memory that nothing else needs until the game starts, between where the game is unpacked to and
; what it is unpacked from, and leaves an interrupt behind that turns some of its colours round and lights the bar. unpack_boot.s ends that. engine/tools/make_loading_file.py makes loading.i:
;
;	SCREEN		where the picture goes: five planes one after another, then its copper list, then the part of this that stays: LEFT_BEHIND
;	loading_packed	the planes and the copper list, packed
;	turning		the colours that are turned round: which, how many - 1, and the colours. Then 0

CUSTOM		equ	$dff000
PLANE		equ	320/8*256

	org	0
; in: a1 = the word where the byteloader keeps which cylinder the head is on. The machine is ours, and all interrupts are off
loading:
	movem.l	d0-d7/a0-a6,-(sp)
	move.l	a1,-(sp)
	lea	loading_packed(pc),a0
	lea	SCREEN,a1
	move.l	#PICTURE_SIZE,d0
	bsr	unpack_start
	moveq	#-1,d7
	lsr.l	#1,d7
	bsr	unpack_some
	lea	stays(pc),a0
	lea	LEFT_BEHIND,a1
	move.w	#(stays_end-stays)/2-1,d0
.copy:
	move.w	(a0)+,(a1)+
	dbra	d0,.copy
	move.l	(sp)+,LEFT_BEHIND+head_at-stays

; the exception vectors back to 0 on a 68010 or better, as in startup.s
	move.l	sp,a2
	lea	.older(pc),a0
	move.l	a0,$10.w
	moveq	#0,d0
	dc.w	$4e7b,$0801			; movec d0,vbr
.older:
	move.l	a2,sp

	lea	CUSTOM,a6
	move.l	#LEFT_BEHIND,$6c.w
.bottom:
	btst	#0,5(a6)			; (at the bottom of the screen, so that it comes all at once)
	beq.s	.bottom
	move.l	#SCREEN+PLANE*5,$080(a6)
	move.w	d0,$088(a6)
	move.w	#$8380,$096(a6)
	move.w	#$c020,$09a(a6)
	movem.l	(sp)+,d0-d7/a0-a6
	move.w	#$2000,sr
	rts

; every fiftieth of a second
stays:
	movem.l	d0-d3/a0-a2,-(sp)
	move.w	#$0020,CUSTOM+$09c
	move.w	#$0020,CUSTOM+$09c
	lea	turning(pc),a0
.colours:
	move.w	(a0)+,d0			; the first colour's register
	beq.s	.turned
	lea	CUSTOM,a1
	add.w	d0,a1
	move.w	(a0)+,d1
	move.w	(a0),d2				; all move up by one
	move.l	a0,a2
	move.w	d1,d3
	subq.w	#1,d3
.up:
	move.w	2(a2),d0
	move.w	d0,(a2)+
	move.w	d0,(a1)+
	dbra	d3,.up
	move.w	d2,(a2)+
	move.w	d2,(a1)
	move.l	a2,a0
	bra.s	.colours
.turned:
	move.w	noise(pc),d0			; sparks
	mulu	#25173,d0
	add.w	#13849,d0
	lea	noise(pc),a0
	move.w	d0,(a0)
	rol.w	#4,d0
	and.w	#6,d0
	move.w	sparks(pc,d0.w),CUSTOM+$180+FLICKER*2

; the bar: from the cylinder that the game starts on to its last, and then, while it is unpacked, by time
LOADED		equ	BAR_CELLS*17/24
CELL_TIME	equ	27				; fiftieths
	move.l	head_at(pc),a0
	move.w	(a0),d0
	sub.w	#FIRST_CYLINDER,d0
	ble.s	.done
	mulu	#LOADED,d0
	divu	#CYLINDERS,d0
	cmp.w	#LOADED,d0
	blt.s	.loading
	lea	waited(pc),a1
	addq.w	#1,(a1)
	moveq	#0,d0
	move.w	(a1),d0
	divu	#CELL_TIME,d0
	add.w	#LOADED,d0
	cmp.w	#BAR_CELLS,d0
	ble.s	.loading
	moveq	#BAR_CELLS,d0
.loading:
	lea	lit(pc),a1
	cmp.w	(a1),d0
	ble.s	.done
	move.w	(a1),d1
	addq.w	#1,(a1)				; one more each time, so it runs
	lea	SCREEN+PLANE*2+BAR_AT,a0
	add.w	d1,a0
	moveq	#7-1,d1
.cell:
	move.b	#1,(a0)
	lea	40(a0),a0
	dbra	d1,.cell
.done:
	movem.l	(sp)+,d0-d3/a0-a2
	rte
sparks:	dc.w	$fb2,$ffa,$e52,$fd6
noise:	dc.w	1987
lit:	dc.w	0
waited:	dc.w	0
head_at: dc.l	0
	include	"loading.i"			; turning
stays_end:

	include	"unpack.s"
	cnop	0,4
loading_packed:
	incbin	"loading.lz"
