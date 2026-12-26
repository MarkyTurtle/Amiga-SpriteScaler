; startup.s - take the machine from AmigaDOS, run the game, and give it back

_LVOSupervisor		equ	-30
_LVOForbid		equ	-132
_LVOPermit		equ	-138
_LVOOldOpenLibrary	equ	-408
_LVOCloseLibrary	equ	-414
_LVOLoadView		equ	-222
_LVOWaitBlit		equ	-228
_LVOWaitTOF		equ	-270
_LVOOwnBlitter		equ	-456
_LVODisownBlitter	equ	-462
gb_ActiView		equ	34
gb_copinit		equ	38
AttnFlags		equ	296

program_entry:
	movem.l	d1-d7/a0-a6,-(sp)
	move.l	$4.w,a6
	btst	#0,AttnFlags+1(a6)		; exception vectors can move on a 68010 or better
	beq.s	.vbr_done
	lea	read_vbr(pc),a5
	jsr	_LVOSupervisor(a6)
	move.l	d0,vector_base
.vbr_done:
	lea	graphics_name,a1
	jsr	_LVOOldOpenLibrary(a6)
	move.l	d0,graphics_base
	beq	.no_graphics

; let the system switch off its own screen: on ECS and AGA that also undoes its special modes
	move.l	d0,a6
	move.l	gb_ActiView(a6),old_view
	sub.l	a1,a1
	jsr	_LVOLoadView(a6)
	jsr	_LVOWaitTOF(a6)
	jsr	_LVOWaitTOF(a6)
	jsr	_LVOOwnBlitter(a6)
	jsr	_LVOWaitBlit(a6)
	move.l	$4.w,a6
	jsr	_LVOForbid(a6)

	lea	CUSTOM,a6
	move.w	INTENAR(a6),old_intena
	move.w	DMACONR(a6),old_dmacon
	move.w	#$7fff,INTENA(a6)
	bsr	clear_intreq
	move.l	vector_base,a0
	move.l	$6c(a0),old_vblank

	bsr	run_game

	lea	CUSTOM,a6
	WAITBLIT
	move.w	#$7fff,INTENA(a6)
	bsr	clear_intreq
	move.w	#$7fff,DMACON(a6)
	move.l	vector_base,a0
	move.l	old_vblank,$6c(a0)
	move.l	graphics_base,a0
	move.l	gb_copinit(a0),COP1LCH(a6)
	move.w	d0,COPJMP1(a6)
	move.w	old_dmacon,d0
	or.w	#$8000,d0
	move.w	d0,DMACON(a6)
	move.w	old_intena,d0
	or.w	#$c000,d0
	move.w	d0,INTENA(a6)

	move.l	$4.w,a6
	jsr	_LVOPermit(a6)
	move.l	graphics_base,a6
	jsr	_LVODisownBlitter(a6)
	move.l	old_view,a1
	jsr	_LVOLoadView(a6)
	jsr	_LVOWaitTOF(a6)
	jsr	_LVOWaitTOF(a6)
	move.l	a6,a1
	move.l	$4.w,a6
	jsr	_LVOCloseLibrary(a6)
.no_graphics:
	movem.l	(sp)+,d1-d7/a0-a6
	moveq	#0,d0
	rts

clear_intreq:
	move.w	#$7fff,INTREQ(a6)
	move.w	#$7fff,INTREQ(a6)		; twice, for a fast processor
	rts

read_vbr:
	dc.w	$4e7a,$0801			; movec vbr,d0
	rte

vector_base:	dc.l	0
graphics_base:	dc.l	0
old_view:	dc.l	0
old_vblank:	dc.l	0
old_intena:	dc.w	0
old_dmacon:	dc.w	0
graphics_name:	dc.b	'graphics.library',0
	even
