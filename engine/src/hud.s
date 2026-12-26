; hud.s - text in hardware sprites, over the top of everything
;
; Six sprites side by side, 12 characters. (Sprites 6 and 7 are lost: scrolling the floor needs an extra fetch at the
; left of every line, and it takes their place.) Each sprite is used three times on the way down the screen, as three panels:
;
;	rows 0-1	top: columns 0-5 at the left of the screen, 6-11 at the right
;	rows 2-6	middle: title, messages, tables
;	row 7		bottom
;
; Sprites have their own colours (17 to 31), are not touched by the blitter, and need no clearing. A panel with
; nothing in it is transparent. Two bits a pixel: 1 or 3 = the letter, 2 = its shadow.

HUD_SPRITES	equ	6
HUD_COLUMNS	equ	HUD_SPRITES*2
HUD_ROWS	equ	8
HUD_ROW_LINES	equ	9			; 7 of letter, one of shadow, one empty

; \1 = name, \2 = screen line, \3 = rows
PANEL	macro
\1_y		equ	\2+$2c
\1_lines	equ	(\3)*HUD_ROW_LINES
	endm
	PANEL	top,6,2
	PANEL	middle,112,5
	PANEL	bottom,242,1

; one sprite's data: for each panel two control words, then two words a line; then two zero words
	rsreset
sp_top		rs.l	1+top_lines
sp_middle	rs.l	1+middle_lines
sp_bottom	rs.l	1+bottom_lines
sp_end		rs.l	1
SPRITE_SIZE	rs.b	0

; build the control words. The data is in a BSS section, but Kickstart 1.x cannot be relied on to clear those
; Changes d0-d7/a0-a2
init_hud:
	lea	hud_sprites,a0
	move.w	#(SPRITE_SIZE*HUD_SPRITES+4)/4-1,d0
.clear:
	clr.l	(a0)+
	dbra	d0,.clear
	lea	hud_shown(pc),a0
	moveq	#HUD_ROWS*HUD_COLUMNS/4-1,d0
.blank:
	move.l	#'    ',(a0)+
	dbra	d0,.blank

	lea	hud_sprites,a0
	lea	hud_x(pc),a1
	moveq	#HUD_SPRITES-1,d7
.sprite:
	move.w	(a1),d0
	move.w	#top_y,d1
	move.w	#top_y+top_lines,d2
	lea	sp_top(a0),a2
	bsr.s	.control
	move.w	HUD_SPRITES*2(a1),d0
	move.w	#middle_y,d1
	move.w	#middle_y+middle_lines,d2
	lea	sp_middle(a0),a2
	bsr.s	.control
	move.w	HUD_SPRITES*2(a1),d0
	move.w	#bottom_y,d1
	move.w	#bottom_y+bottom_lines,d2
	lea	sp_bottom(a0),a2
	bsr.s	.control
	addq.l	#2,a1
	lea	SPRITE_SIZE(a0),a0
	dbra	d7,.sprite
	rts

; in: d0 = x, d1 = first raster line, d2 = line after the last, a2 = control words. Changes d0-d4
.control:
	add.w	#$80,d0
	moveq	#0,d3				; second word: end line, high bits, low bit of x
	move.b	d2,d3
	lsl.w	#8,d3
	btst	#8,d1
	beq.s	.start_low
	addq.w	#4,d3
.start_low:
	btst	#8,d2
	beq.s	.end_low
	addq.w	#2,d3
.end_low:
	lsr.w	#1,d0
	bcc.s	.even
	addq.w	#1,d3
.even:
	move.w	d1,d4
	lsl.w	#8,d4
	move.b	d0,d4
	move.w	d4,(a2)+
	move.w	d3,(a2)
	rts

; print a string. Only characters that differ from what is there are drawn, so printing every frame is cheap.
; in:	a0 = text, ending in 0: space, - . : 0-9 A-Z
;	d0.w = row, d1.w = column
; out:	a0 = after the 0. Changes d0-d3/a1-a3
hud_print:
	move.w	d0,d2
	mulu	#HUD_COLUMNS,d2
	add.w	d1,d2
	lea	hud_shown(pc),a1
	add.w	d2,a1				; a1 = what is there now
	add.w	d0,d0
	lea	hud_rows(pc),a2
	move.w	(a2,d0.w),d0		; d0 = offset of the row in a sprite
.next:
	moveq	#0,d2
	move.b	(a0)+,d2
	beq	.done
	cmp.b	(a1)+,d2
	beq	.same
	move.b	d2,-1(a1)
	move.w	d1,d3
	lsr.w	#1,d3
	mulu	#SPRITE_SIZE,d3
	add.w	d0,d3
	lea	hud_sprites,a3
	add.w	d3,a3
	btst	#0,d1
	beq.s	.left
	addq.l	#1,a3
.left:
	sub.w	#' ',d2
	lsl.w	#3,d2
	lea	font(pc),a2
	add.w	d2,a2
	moveq	#0,d3				; the line above, moved right: the shadow
	rept	8
	move.b	(a2)+,d2
	move.b	d2,(a3)
	move.b	d3,2(a3)
	addq.l	#4,a3
	move.b	d2,d3
	lsr.b	#1,d3
	endr
.same:
	addq.w	#1,d1
	bra	.next
.done:
	rts

hud_rows:
	dc.w	sp_top+4,sp_top+4+HUD_ROW_LINES*4
ROW	set	0
	rept	5
	dc.w	sp_middle+4+ROW*HUD_ROW_LINES*4
ROW	set	ROW+1
	endr
	dc.w	sp_bottom+4

; clear the middle panel. Changes d0-d4/a0-a3
hud_clear_middle:
	moveq	#2,d4
.row:
	lea	hud_blank(pc),a0
	move.w	d4,d0
	moveq	#0,d1
	bsr	hud_print
	addq.w	#1,d4
	cmp.w	#7,d4
	bne.s	.row
	rts
hud_blank:	dcb.b	HUD_COLUMNS,' '
		dc.b	0
	even

; print a number with leading zeros.
; in: d0.w = row, d1.w = column, d2.l = number, d3.w = digits (up to 8). Changes d0-d4/a0-a3
hud_number:
	lea	hud_digits+8(pc),a0
.digit:
	swap	d2				; 32 by 16 bit division, in two halves
	moveq	#0,d4
	move.w	d2,d4
	divu	#10,d4
	move.w	d4,d2
	swap	d2
	move.w	d2,d4
	divu	#10,d4
	move.w	d4,d2
	swap	d4
	add.b	#'0',d4
	move.b	d4,-(a0)
	subq.w	#1,d3
	bne.s	.digit
	bra	hud_print

hud_digits:	ds.b	8
		dc.b	0
	even

hud_x:
	dc.w	8,24,40,264,280,296		; top
	dc.w	112,128,144,160,176,192		; middle and bottom

hud_colours:					; 16 to 31: a pair of sprites shares four
	dc.w	0,$fff,$000,$fff, 0,$fff,$000,$fff, 0,$fff,$000,$fff, 0,$fff,$000,$fff

hud_shown:	ds.b	HUD_ROWS*HUD_COLUMNS

; 8 bytes a character from space to Z; letters are 5 x 7
font:	include	"font.i"
	even
