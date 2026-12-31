; fetch.s - the picture fetched 32 pixels at a time, on a machine with the AGA chips
;
; That takes half of the time on the bus, for five planes nearly a quarter of all there is, and the blitter gets it. Four things are different:
;
; - Fetching starts 32 pixels before the picture and not 16, for scrolling, and takes 44 bytes a line and not 42 (FETCH_HERE). This is so early that the sprites from the sixth on may get no data any more. Both
;   panels need six. So they keep the old way, and only what is between them has the new one, and only in a race: at other times there is a panel there as well.
; - Every address is a multiple of 4. That is why a game with WIDE_FETCH has two more bytes in each row of its screen buffers. The old way starts at the second word of a row, the new one at the first.
; - The place of a line has 32 steps of a pixel, and then goes on by four bytes: floor_columns is changed once.
; - Where it goes from one way to the other the end of the line before has to go two bytes further, or less far.
;
; The old way takes 42 bytes a line, as on the older chips. floor.s only knows the new way, on such a machine. fetch_list changes the lines that have the old one afterwards.

FETCH_WIDE	equ	$000d				; FMODE: this, and sprites 64 pixels wide (wide.s)
WIDE_BYTES	equ	44
WIDE_MOD	equ	FETCH_BYTES-WIDE_BYTES		; what the modulo is less
FETCH_16	equ	14				; the bit of BPLCON1 for 16 pixels, of the back playfield

; once, before there are copper lists. Changes d0-d2/a0-a2
fetch_setup:
	tst.b	aga
	beq	.done
	tas	fetch_ready
	bne	.done
	lea	floor_columns,a0
	move.w	#COLUMN_MAX-COLUMN_MIN,d1
.column:
	move.w	2(a0),d0
	btst	#1,d0
	bne.s	.sixteen
	subq.w	#2,2(a0)
	bra.s	.next
.sixteen:
	or.w	#1<<FETCH_16,(a0)
.next:
	addq.l	#4,a0
	dbra	d1,.column
	lea	fetch_places(pc),a0
	moveq	#FETCHES-1,d1
.place:
	move.l	(a0)+,a1
	move.w	(a0)+,d0
	add.w	d0,(a1)
	dbra	d1,.place
	move.l	sp,a1				; (as in startup.s)
	lea	.older(pc),a0
	move.l	a0,$10.w
	moveq	#0,d0				; (a 68020 may have some of these in its cache)
	move.w	#$0809,d0
	dc.w	$4e7b,$0002			; movec d0,cacr
.older:
	move.l	a1,sp
.done:
	rts
PLACE	macro
	dc.l	fetch_at_\<PLACE_NOW>+2
	dc.w	fetch_sign_\<PLACE_NOW>*(WIDE_BYTES-FETCH_BYTES)
PLACE_NOW	set	PLACE_NOW+1
	endm
PLACE_NOW	set	0
fetch_places:
	rept	FETCHES
	PLACE
	endr
screen_mod:	dc.w	SCREEN_MOD			; the old way,
fetch_from:	dc.l	$003000d0			; and its DDFSTRT and DDFSTOP
fetch_ready:	dc.w	0

; floor.s is done with a list: which lines have which? in: a1 = list, d0 = where its floor starts. out: d0, the same or 2 more. Changes d1-d5/a0/a2
fetch_list:
	tst.b	aga
	beq	.done
	lea	COPPER_PANEL+pc_width+2(a1),a2
	move.w	screen_mod(pc),d1
	cmp.w	#FETCH_WIDE,ch_wide-copper_head+2(a1)
	beq.s	.wide
	move.w	d1,ch_before-copper_head+2(a1)
	move.w	d1,ch_before-copper_head+6(a1)
	move.w	d1,(a2)
	move.w	#$30,ch_fetch-copper_head+2(a1)
	move.w	#$d0,ch_fetch-copper_head+6(a1)	; (not $d8: then the fourth plane does not get its modulo)
	move.w	d1,ch_fetch-copper_head+10(a1)
	move.w	d1,ch_fetch-copper_head+14(a1)
	or.w	#2,ch_front2-copper_head+6(a1)
	or.w	#2,ch_front3-copper_head+6(a1)
	clr.w	BACKDROP_AT+copper_head_end-copper_head(a1)	; the backdrop's lines will not be as floor.s left them
	lea	copper_head_end-copper_head(a1),a0
	moveq	#0,d3
	btst	#FETCH_16-8,fc_scroll+2(a0)	; the first line
	bne.s	.first
	moveq	#2,d3
.first:
	bclr	#FETCH_16-8,fc_scroll+2(a0)
	add.l	d3,d0
	subq.w	#2,d3
	lea	FLOOR_COPPER(a0),a0
	move.w	#FLOOR_LINES-1-1,d1
	bra.s	.line
.wide:
	subq.w	#2,d1
	move.w	d1,ch_before-copper_head+2(a1)
	move.w	d1,ch_before-copper_head+6(a1)
	addq.w	#2+WIDE_MOD+2,d1
	move.w	d1,(a2)
	subq.w	#2,d1
	move.w	d1,ch_fetch-copper_head+10(a1)
	move.w	d1,ch_fetch-copper_head+14(a1)
	move.w	#$28,ch_fetch-copper_head+2(a1)
	move.w	#$c8,ch_fetch-copper_head+6(a1)
	and.w	#-3,ch_front2-copper_head+6(a1)
	and.w	#-3,ch_front3-copper_head+6(a1)
	moveq	#0,d3
	lea	copper_head_end-copper_head+(PANEL_LINE+1-FLOOR_FIRST)*FLOOR_COPPER(a1),a0
	moveq	#SCREEN_H-PANEL_LINE-1-1,d1
.line:						; d3 = how many bytes further the line before ended than floor.s thinks: it may start a word later, and has a word less
	moveq	#0,d4
	bclr	#FETCH_16-8,fc_scroll+2(a0)
	bne.s	.same
	moveq	#2,d4
.same:
	sub.w	d4,d3
	sub.w	d3,FIRST_MODULO(a0)
	move.w	d4,d3
	subq.w	#2,d3
	lea	FLOOR_COPPER(a0),a0
	dbra	d1,.line
.done:
	rts
